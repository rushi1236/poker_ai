from __future__ import annotations

import logging
import random
from typing import Dict, List

try:
    from core.game import PokerTable
except ImportError:
    from backend.core.game import PokerTable

try:
    from bots.bots import create_bot
except ImportError:
    from backend.bots.bots import create_bot


logger = logging.getLogger(__name__)


def _coerce_action(decision: dict) -> tuple[str, int]:
    action = str(decision.get("action", "fold") or "fold").lower()
    amount = int(decision.get("amount", 0) or 0)

    if action not in {"fold", "check", "call", "raise"}:
        raise ValueError(f"Unsupported bot action: {decision}")

    if action != "raise":
        amount = 0

    return action, amount


def _player_snapshot(state: dict, player_name: str) -> dict:
    for player in state.get("players", []):
        if player.get("name") == player_name:
            return player
    return {}


def _other_player_snapshot(state: dict, player_name: str) -> dict:
    for player in state.get("players", []):
        if player.get("name") != player_name:
            return player
    return {}


def _build_action_event(
    *,
    hand_num: int,
    seed: int,
    state: dict,
    current_player: str,
    action: str,
    amount: int,
    bot_a,
    bot_b,
    action_log: list[dict],
) -> dict:
    actor = _player_snapshot(state, current_player)
    opponent = _other_player_snapshot(state, current_player)
    actor_role = "bot_a" if current_player == bot_a.name else "bot_b"
    street = str(state.get("betting_round", "preflop") or "preflop")
    current_bet = int(state.get("current_bet", 0) or 0)
    player_bet = int(actor.get("current_bet", 0) or 0)
    to_call = max(0, current_bet - player_bet)
    preflop_raises_before = sum(
        1
        for event in action_log
        if event.get("street") == "preflop" and event.get("action") == "raise"
    )
    big_blind = int(state.get("big_blind", 20) or 20)

    return {
        "hand_num": hand_num,
        "seed": seed,
        "player": current_player,
        "actor_role": actor_role,
        "difficulty": getattr(bot_a if actor_role == "bot_a" else bot_b, "difficulty", actor_role),
        "seat": actor.get("seat"),
        "on_button": bool(actor.get("on_button", False)),
        "street": street,
        "action": action,
        "amount": amount,
        "pot_before": int(state.get("pot", 0) or 0),
        "current_bet_before": current_bet,
        "player_current_bet_before": player_bet,
        "player_stack_before": int(actor.get("chips", 0) or 0),
        "opponent_stack_before": int(opponent.get("chips", 0) or 0),
        "to_call": to_call,
        "facing_bet": to_call > 0,
        "facing_raise": to_call > 0 and current_bet > big_blind,
        "preflop_raise_count_before": preflop_raises_before,
        "is_three_bet": street == "preflop" and action == "raise" and preflop_raises_before >= 1,
        "legal_actions": list(state.get("legal_actions", {}).get(current_player, []) or []),
    }


def _finalize_result(
    *,
    table: PokerTable,
    bot_a,
    bot_b,
    hand_num: int,
    hand_seed: int,
    starting_chips: dict,
    n_actions: int,
    pot_at_end: int,
    action_log: list[dict],
    timed_out: bool = False,
    crashed: bool = False,
    error: str | None = None,
    illegal_action_count: int = 0,
) -> dict:
    ending_chips = {player.name: player.chips for player in table.players}
    bot_a_profit = ending_chips.get(bot_a.name, starting_chips.get(bot_a.name, 0)) - starting_chips.get(bot_a.name, 0)
    bot_b_profit = ending_chips.get(bot_b.name, starting_chips.get(bot_b.name, 0)) - starting_chips.get(bot_b.name, 0)

    if crashed or timed_out:
        bot_a_profit = 0
        bot_b_profit = 0
        winner = "tie"
    elif bot_a_profit > bot_b_profit:
        winner = bot_a.name
    elif bot_b_profit > bot_a_profit:
        winner = bot_b.name
    else:
        winner = "tie"

    went_to_showdown = getattr(table.betting_round, "value", "") == "showdown" and sum(
        1 for player in table.players if not player.folded
    ) > 1

    bot_a_on_button = any(player.name == bot_a.name and player.seat == table.dealer_seat for player in table.players)

    return {
        "hand_num": hand_num,
        "winner": winner,
        "pot": pot_at_end,
        "bot_a_profit": bot_a_profit,
        "bot_b_profit": bot_b_profit,
        "n_actions": n_actions,
        "went_to_showdown": went_to_showdown,
        "seed": hand_seed,
        "action_log": action_log,
        "timed_out": bool(timed_out),
        "crashed": bool(crashed),
        "illegal_action_count": int(illegal_action_count),
        "error": error,
        "bot_a_on_button": bot_a_on_button,
        "bot_b_on_button": not bot_a_on_button,
        "final_round": getattr(table.betting_round, "value", "unknown"),
        "big_blind": table.big_blind,
    }


def _play_single_hand(bot_a, bot_b, hand_num: int, seed: int) -> dict:
    hand_seed = seed + hand_num
    random.seed(hand_seed)

    table = PokerTable(
        table_id=f"eval_{hand_num}",
        small_blind=10,
        big_blind=20,
        buy_in=1000,
    )
    # start_hand() increments _hand_seed before shuffling, so set one lower.
    table._hand_seed = hand_seed - 1

    if hand_num % 2 == 1:
        table.add_player(bot_a.name, is_bot=True, bot_difficulty=getattr(bot_a, "difficulty", "unknown"), bot_instance=bot_a)
        table.add_player(bot_b.name, is_bot=True, bot_difficulty=getattr(bot_b, "difficulty", "unknown"), bot_instance=bot_b)
    else:
        table.add_player(bot_b.name, is_bot=True, bot_difficulty=getattr(bot_b, "difficulty", "unknown"), bot_instance=bot_b)
        table.add_player(bot_a.name, is_bot=True, bot_difficulty=getattr(bot_a, "difficulty", "unknown"), bot_instance=bot_a)

    starting_chips = {player.name: player.chips for player in table.players}
    action_log: list[dict] = []
    illegal_action_count = 0

    try:
        state = table.start_hand()
        if "error" in state:
            raise RuntimeError(state["error"])
        state = table.get_state()

        n_actions = 0
        max_actions = 200
        pot_at_end = int(state.get("pot", 0) or 0)

        while state.get("hand_active", False):
            if n_actions >= max_actions:
                return _finalize_result(
                    table=table,
                    bot_a=bot_a,
                    bot_b=bot_b,
                    hand_num=hand_num,
                    hand_seed=hand_seed,
                    starting_chips=starting_chips,
                    n_actions=n_actions,
                    pot_at_end=pot_at_end,
                    action_log=action_log,
                    timed_out=True,
                    illegal_action_count=illegal_action_count,
                )

            current_player = state.get("current_player")
            if current_player is None:
                break

            acting_bot = bot_a if current_player == bot_a.name else bot_b
            decision = acting_bot.decide_action(state, current_player)
            action, amount = _coerce_action(decision)
            action_log.append(
                _build_action_event(
                    hand_num=hand_num,
                    seed=hand_seed,
                    state=state,
                    current_player=current_player,
                    action=action,
                    amount=amount,
                    bot_a=bot_a,
                    bot_b=bot_b,
                    action_log=action_log,
                )
            )

            result = table.process_action(current_player, action, amount)
            if "error" in result:
                illegal_action_count += 1
                return _finalize_result(
                    table=table,
                    bot_a=bot_a,
                    bot_b=bot_b,
                    hand_num=hand_num,
                    hand_seed=hand_seed,
                    starting_chips=starting_chips,
                    n_actions=n_actions + 1,
                    pot_at_end=pot_at_end,
                    action_log=action_log,
                    crashed=True,
                    illegal_action_count=illegal_action_count,
                    error=(
                        f"process_action failed for {current_player}: {result['error']} "
                        f"| decision={decision}"
                    ),
                )

            state = table.get_state()
            pot_at_end = max(pot_at_end, int(state.get("pot", 0) or 0))
            n_actions += 1

        return _finalize_result(
            table=table,
            bot_a=bot_a,
            bot_b=bot_b,
            hand_num=hand_num,
            hand_seed=hand_seed,
            starting_chips=starting_chips,
            n_actions=n_actions,
            pot_at_end=pot_at_end,
            action_log=action_log,
            illegal_action_count=illegal_action_count,
        )
    except Exception as error:
        logger.warning(
            "Hand %s for %s vs %s crashed: %s",
            hand_num,
            bot_a.name,
            bot_b.name,
            error,
        )
        return _finalize_result(
            table=table,
            bot_a=bot_a,
            bot_b=bot_b,
            hand_num=hand_num,
            hand_seed=hand_seed,
            starting_chips=starting_chips,
            n_actions=0,
            pot_at_end=0,
            action_log=action_log,
            crashed=True,
            illegal_action_count=illegal_action_count,
            error=str(error),
        )


def run_matchup(bot_a, bot_b, n_hands, seed) -> List[dict]:
    """
    Runs n_hands hands of bot_a vs bot_b using PokerTable from core/game.py.
    """
    results: List[dict] = []
    difficulty_a = getattr(bot_a, "difficulty", bot_a.name)
    difficulty_b = getattr(bot_b, "difficulty", bot_b.name)

    for hand_num in range(1, n_hands + 1):
        result = _play_single_hand(bot_a, bot_b, hand_num, seed)
        results.append(result)

        if hand_num % 100 == 0 or hand_num == n_hands:
            print(
                f"Running {difficulty_a} vs {difficulty_b} | seed={seed} | hand {hand_num}/{n_hands}..."
            )

    return results


def run_tournament(matchups, n_hands_per_matchup, seeds) -> Dict[str, Dict[str, List[dict]]]:
    """
    Runs multiple matchups across multiple seeds.
    """
    tournament_results: Dict[str, Dict[str, List[dict]]] = {}

    for difficulty_a, difficulty_b in matchups:
        matchup_key = f"{difficulty_a}_vs_{difficulty_b}"
        tournament_results[matchup_key] = {}

        for seed in seeds:
            bot_a = create_bot("bot_a", difficulty_a)
            bot_b = create_bot("bot_b", difficulty_b)
            tournament_results[matchup_key][f"seed_{seed}"] = run_matchup(
                bot_a, bot_b, n_hands_per_matchup, seed
            )

    return tournament_results
