#backend/core/game.py
"""
Texas Hold'em Game Logic - PRODUCTION READY v2.1
CRITICAL FIX: Unified all_in property (removed is_all_in alias)
All bugs fixed: proper all-in handling, round completion, pot calculation
Compatible with existing server.py, bots.py, and frontend
"""
import logging
from typing import List, Dict, Optional, Tuple, Any
from dataclasses import dataclass, field
import random
from enum import Enum

try:
    from backend.core.logging_config import setup_logging
except ImportError:
    from core.logging_config import setup_logging


logger = setup_logging("backend.core.game", level=logging.DEBUG)


class BettingRound(Enum):
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"


@dataclass
class Player:
    """Represents a player at the poker table"""
    name: str
    chips: int
    seat: int
    is_bot: bool = False
    bot_difficulty: str = "medium"
    bot_instance: Optional[object] = None

    # Hand state
    hand: List[str] = field(default_factory=list)
    current_bet: int = 0
    total_bet: int = 0
    folded: bool = False

    # CRITICAL FIX: Single source of truth for all-in status
    all_in: bool = False
    acted_this_round: bool = False

    # ADDED: Property for backwards compatibility with any code using is_all_in
    @property
    def is_all_in(self) -> bool:
        """Compatibility alias - always returns all_in value"""
        return self.all_in

    @is_all_in.setter
    def is_all_in(self, value: bool):
        """Compatibility setter - sets all_in"""
        self.all_in = value

    def reset_for_hand(self):
        """Reset player state for new hand"""
        self.hand = []
        self.current_bet = 0
        self.total_bet = 0
        self.folded = False
        self.all_in = False
        self.acted_this_round = False

    def reset_for_round(self):
        """Reset player state for new betting round"""
        self.current_bet = 0
        self.acted_this_round = False

    @property
    def id(self) -> str:
        """Compatibility property for bots"""
        return self.name


class PokerTable:
    """Manages a poker table and game state"""

    def __init__(self, table_id: str, variant: str = "no-limit",
                 small_blind: int = 10, big_blind: int = 20, buy_in: int = 1000):
        self.table_id = table_id
        self.variant = variant
        self.small_blind = small_blind
        self.big_blind = big_blind
        self.buy_in = buy_in

        # Game state
        self.players: List[Player] = []
        self.community_cards: List[str] = []
        self.pot: int = 0
        self.current_bet: int = 0
        self.dealer_seat: int = -1
        self.current_player_idx: int = 0
        self.betting_round: BettingRound = BettingRound.PREFLOP
        self.hand_active: bool = False
        self.deck: List[str] = []
        self._hand_seed: int = 0

        # Actions this round
        self.actions_this_round: List[Dict] = []
        self.last_raiser_idx: Optional[int] = None

    def add_player(self, name: str, is_bot: bool = False,
                   bot_difficulty: str = "medium", bot_instance=None) -> bool:
        """Add a player to the table"""
        if len(self.players) >= 9:
            return False

        if any(p.name == name for p in self.players):
            logger.warning(f"Player {name} already at table")
            return False

        seat = len(self.players)
        player = Player(
            name=name,
            chips=self.buy_in,
            seat=seat,
            is_bot=is_bot,
            bot_difficulty=bot_difficulty,
            bot_instance=bot_instance
        )

        self.players.append(player)
        logger.info(f"Added {name} to table {self.table_id} at seat {seat}")
        return True

    def start_hand(self) -> Dict:
        """Start a new hand"""
        if len(self.players) < 2:
            return {"error": "Need at least 2 players"}

        # Fix 5: Rotate dealer so position advantage is shared across hands
        if self.hand_active is False and len(self.players) > 0:
            self.dealer_seat = (self.dealer_seat + 1) % len(self.players)
        # Increment seed so each hand gets a different shuffle
        self._hand_seed += 1

        # Reset all players
        for p in self.players:
            p.reset_for_hand()

        # Reset game state
        self.community_cards = []
        self.pot = 0
        self.current_bet = 0
        self.betting_round = BettingRound.PREFLOP
        self.hand_active = True
        self.actions_this_round = []
        self.last_raiser_idx = None

        # Create and shuffle deck
        self._create_deck()

        # Deal hole cards
        for player in self.players:
            player.hand = [self.deck.pop(), self.deck.pop()]

        # Post blinds
        active_players = [p for p in self.players if not p.folded]
        if len(active_players) == 2:
            sb_idx = self.dealer_seat
            bb_idx = (self.dealer_seat + 1) % len(self.players)
        else:
            sb_idx = (self.dealer_seat + 1) % len(self.players)
            bb_idx = (self.dealer_seat + 2) % len(self.players)

        # Post small blind
        sb_player = self.players[sb_idx]
        sb_amount = min(self.small_blind, sb_player.chips)
        sb_player.chips -= sb_amount
        sb_player.current_bet = sb_amount
        sb_player.total_bet = sb_amount
        self.pot += sb_amount
        if sb_player.chips == 0:
            sb_player.all_in = True
        logger.info(f"{sb_player.name} posted small blind {sb_amount}")

        # Post big blind
        bb_player = self.players[bb_idx]
        bb_amount = min(self.big_blind, bb_player.chips)
        bb_player.chips -= bb_amount
        bb_player.current_bet = bb_amount
        bb_player.total_bet = bb_amount
        self.pot += bb_amount
        self.current_bet = bb_amount
        self.last_raiser_idx = bb_idx
        if bb_player.chips == 0:
            bb_player.all_in = True
        logger.info(f"{bb_player.name} posted big blind {bb_amount} (pot: {self.pot})")

        # Set first to act
        if len(active_players) == 2:
            self.current_player_idx = sb_idx
        else:
            self.current_player_idx = (bb_idx + 1) % len(self.players)

        first_actor = self.players[self.current_player_idx]
        logger.info(f"✅ Hand started, first actor: {first_actor.name}")

        return self.get_game_state()

    def player_action(self, player_name: str, action_str: str) -> Dict:
        """
        Process player action - COMPATIBILITY WRAPPER for server.py
        action_str format: "fold", "check", "call", "raise 100", "bet 50"
        """
        if not self.hand_active:
            return {"ok": False, "msg": "No active hand"}

        # Parse action string
        parts = action_str.strip().lower().split()
        action = parts[0]
        amount = int(parts[1]) if len(parts) > 1 else 0

        # Process action
        result = self.process_action(player_name, action, amount)

        if "error" in result:
            return {"ok": False, "msg": result["error"]}

        return {"ok": True, "msg": "Action processed"}

    def process_action(self, player_name: str, action: str, amount: int = 0) -> Dict:
        """Process a player action"""
        if not self.hand_active:
            return {"error": "No active hand"}

        # Find player
        player = next((p for p in self.players if p.name == player_name), None)
        if not player:
            return {"error": "Player not found"}

        # Verify it's their turn
        if self.players[self.current_player_idx].name != player_name:
            return {"error": f"Not your turn (current: {self.players[self.current_player_idx].name})"}

        # Verify player can act
        if player.folded or player.all_in:
            return {"error": "Player cannot act"}

        # Process action
        result = self._execute_action(player, action, amount)
        if "error" in result:
            return result

        # Mark player as having acted
        player.acted_this_round = True

        # Record action
        self.actions_this_round.append({
            "player": player_name,
            "action": action,
            "amount": amount
        })

        # Check if round is complete
        if self._check_round_complete():
            self._advance_round()
        else:
            # Move to next player
            self._next_player()

        return self.get_game_state()

    def _execute_action(self, player: Player, action: str, amount: int) -> Dict:
        """Execute a single action"""
        if action == "fold":
            player.folded = True
            logger.info(f"❌ Fold: {player.name}")

        elif action == "check":
            if player.current_bet < self.current_bet:
                return {"error": "Cannot check, must call or raise"}
            logger.info(f"✔️ Check: {player.name}")

        elif action == "call":
            call_amount = max(0, self.current_bet - player.current_bet)
            actual_call = min(call_amount, player.chips)

            player.chips -= actual_call
            player.current_bet += actual_call
            player.total_bet += actual_call
            self.pot += actual_call

            if player.chips == 0:
                player.all_in = True

            logger.info(f"📞 Call: {player.name} called {actual_call}")

        elif action in ["raise", "bet"]:
            # Calculate how much they need to put in
            if amount < self.current_bet * 2 and player.chips > self.current_bet * 2 - player.current_bet:
                return {"error": f"Raise must be at least {self.current_bet * 2}"}
            if amount <= player.current_bet and player.chips > 0:
                return {"error": "Raise must increase bet"}

            # How much to add to their current bet
            raise_cost = max(0, amount - player.current_bet)
            actual_raise = min(raise_cost, player.chips)

            player.chips -= actual_raise
            player.current_bet += actual_raise
            player.total_bet += actual_raise
            self.pot += actual_raise

            # Update table's current bet
            new_bet = player.current_bet
            self.current_bet = new_bet
            self.last_raiser_idx = player.seat

            # Reset acted flags for other active players
            for p in self.players:
                if p.seat != player.seat and not p.folded and not p.all_in:
                    p.acted_this_round = False

            if player.chips == 0:
                player.all_in = True

            logger.info(f"⬆ Raise: {player.name} to {new_bet}")
        else:
            return {"error": f"Unknown action: {action}"}

        return {"success": True}

    def _check_round_complete(self) -> bool:
        """
        Check if betting round is complete.
        FIXED: Proper handling of all-in scenarios
        """
        non_folded = [p for p in self.players if not p.folded]

        # Only one non-folded player left → hand over
        if len(non_folded) <= 1:
            return True

        # Players who can still act (not folded, not all-in)
        can_act = [p for p in non_folded if not p.all_in]

        # No one can act (all are all-in or folded) → advance to showdown
        if len(can_act) == 0:
            return True

        # Check if all players who can act have acted
        if not all(p.acted_this_round for p in can_act):
            return False

        # Check if all players who can act have matched the current bet
        for player in can_act:
            if player.current_bet < self.current_bet:
                return False

        return True

    def _advance_round(self) -> None:
        """Advance to next betting round or showdown - FIXED ALL-IN HANDLING"""
        non_folded = [p for p in self.players if not p.folded]

        # Check if hand is over (only one player left not folded)
        if len(non_folded) == 1:
            winner = non_folded[0]
            winner.chips += self.pot
            logger.info(f"🏆 {winner.name} wins {self.pot} (others folded)")
            self.hand_active = False
            self.betting_round = BettingRound.SHOWDOWN
            return

        # Reset for new round
        for player in self.players:
            player.reset_for_round()

        self.actions_this_round = []
        self.last_raiser_idx = None
        self.current_bet = 0  # Reset current bet for new round

        # Check if everyone is all-in → fast-forward to showdown
        can_act = [p for p in non_folded if not p.all_in]

        if len(can_act) == 0:
            # Everyone all-in, deal remaining cards and go to showdown
            logger.info(f"⚡ All players all-in, fast-forwarding to showdown")

            if self.betting_round == BettingRound.PREFLOP:
                self._deal_flop()
                self._deal_turn()
                self._deal_river()
            elif self.betting_round == BettingRound.FLOP:
                self._deal_turn()
                self._deal_river()
            elif self.betting_round == BettingRound.TURN:
                self._deal_river()

            self._showdown()
            return

        # Normal round advancement
        if self.betting_round == BettingRound.PREFLOP:
            self._deal_flop()
            self.betting_round = BettingRound.FLOP
            logger.info(f"📍 Advanced to flop, community: {self.community_cards}")

        elif self.betting_round == BettingRound.FLOP:
            self._deal_turn()
            self.betting_round = BettingRound.TURN
            logger.info(f"📍 Advanced to turn, community: {self.community_cards}")

        elif self.betting_round == BettingRound.TURN:
            self._deal_river()
            self.betting_round = BettingRound.RIVER
            logger.info(f"📍 Advanced to river, community: {self.community_cards}")

        elif self.betting_round == BettingRound.RIVER:
            self._showdown()
            return

        # Set first to act for new round
        # Find first non-folded, non-all-in player after dealer
        self.current_player_idx = (self.dealer_seat + 1) % len(self.players)
        max_iterations = len(self.players)
        iterations = 0

        while iterations < max_iterations:
            current = self.players[self.current_player_idx]
            if not current.folded and not current.all_in:
                break
            self.current_player_idx = (self.current_player_idx + 1) % len(self.players)
            iterations += 1

        # If no one can act, go straight to next round
        if iterations >= max_iterations:
            logger.warning("No active players found, advancing again")
            self._advance_round()

    def _next_player(self) -> None:
        """Move to next active player"""
        original_idx = self.current_player_idx
        max_iterations = len(self.players)
        iterations = 0

        while iterations < max_iterations:
            self.current_player_idx = (self.current_player_idx + 1) % len(self.players)
            player = self.players[self.current_player_idx]

            # Found an active player who can act
            if not player.folded and not player.all_in:
                break

            iterations += 1

        # Wrapped around without finding anyone
        if iterations >= max_iterations:
            logger.warning("No active players in _next_player, advancing round")
            self._advance_round()

    def _deal_flop(self) -> None:
        """Deal the flop (3 cards)"""
        self.deck.pop()  # Burn card
        self.community_cards = [self.deck.pop() for _ in range(3)]

    def _deal_turn(self) -> None:
        """Deal the turn (1 card)"""
        self.deck.pop()  # Burn card
        self.community_cards.append(self.deck.pop())

    def _deal_river(self) -> None:
        """Deal the river (1 card)"""
        self.deck.pop()  # Burn card
        self.community_cards.append(self.deck.pop())

    def _showdown(self) -> None:
        """Determine winner(s) and distribute pot using robust side-pot logic"""
        non_folded = [p for p in self.players if not p.folded]

        if len(non_folded) == 1:
            winner = non_folded[0]
            winner.chips += self.pot
            logger.info(f"🏆 {winner.name} wins {self.pot}")
            # cleanup per-hand totals
            for p in self.players:
                p.current_bet = 0
                p.total_bet = 0
            self.pot = 0
            self.hand_active = False
            self.betting_round = BettingRound.SHOWDOWN
            return

        # Safe import of evaluate_hand
        try:
            from backend.core.hand_evaluator import evaluate_hand
        except ImportError:
            from core.hand_evaluator import evaluate_hand

        # Map player -> hand rank for tie-break convenience (not used directly by settlement)
        player_hands = []
        for player in non_folded:
            hand_rank = evaluate_hand(player.hand, self.community_cards)
            player_hands.append((player, hand_rank))

        # Prepare contributors list for settlement (use total_bet as committed amount)
        contributors_for_settlement = []
        for p in self.players:
            committed = getattr(p, "total_bet", 0)
            # include players with committed > 0 (they contributed to pot)
            contributors_for_settlement.append({"id": p.name, "committed": int(committed)})

        # Define winner-chooser function for a given side-pot's contributors.
        # It evaluates only the players who are eligible for that side-pot.
        def best_winners_for_contributors(contributors: List[Dict[str, int]]) -> List[str]:
            # Build list of player objects for current contributors
            eligible_players = []
            contributor_ids = {c["id"] for c in contributors}
            for pl in non_folded:
                if pl.name in contributor_ids:
                    eligible_players.append(pl)

            # Evaluate their hand ranks
            ranks = []
            for pl in eligible_players:
                ranks.append((pl, evaluate_hand(pl.hand, self.community_cards)))

            # Determine best rank (assuming evaluate_hand returns comparable tuples)
            if not ranks:
                return []

            # sort descending: higher rank is better
            ranks.sort(key=lambda x: (x[1][0], x[1][1]) if isinstance(x[1], (list, tuple)) else x[1], reverse=True)
            best_rank = ranks[0][1]
            winners = [pl.name for pl, r in ranks if r == best_rank]
            return winners

        # Import robust distribute_pots implementation (try backend path first)
        try:
            try:
                from backend.core.settlement import distribute_pots
            except ImportError:
                from core.settlement import distribute_pots
        except Exception:
            # If distribute_pots not present, fall back to equal split among non-folded
            logger.warning("distribute_pots not found, falling back to equal split")
            winners = [p for p, r in player_hands if r == player_hands[0][1]]
            pot_share = self.pot // len(winners)
            for winner in winners:
                winner.chips += pot_share
            winner_names = [w.name for w in winners]
            logger.info(f"🏆 Showdown winners: {winner_names}, each wins {pot_share}")
            # cleanup
            for p in self.players:
                p.current_bet = 0
                p.total_bet = 0
            self.pot = 0
            self.hand_active = False
            self.betting_round = BettingRound.SHOWDOWN
            return

        # Call distribute_pots with contributors and chooser
        allocations = distribute_pots(contributors_for_settlement, best_winners_for_contributors)

        # Apply allocations to players' stacks (atomic-like update)
        # Log totals for sanity check
        total_allocated = sum(allocations.values())
        if total_allocated != self.pot:
            logger.warning(f"Allocated {total_allocated} but pot was {self.pot} - check settlement logic")

        for p in self.players:
            won = allocations.get(p.name, 0)
            if won:
                p.chips += int(won)
        logger.info(f"🏆 Showdown allocations: {allocations}")

        # cleanup per-hand totals and pot
        for p in self.players:
            p.current_bet = 0
            p.total_bet = 0
        self.pot = 0
        self.hand_active = False
        self.betting_round = BettingRound.SHOWDOWN

    def _create_deck(self) -> None:
        """Create and shuffle a standard 52-card deck"""
        ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
        suits = ['h', 'd', 'c', 's']
        self.deck = [f"{rank}{suit}" for rank in ranks for suit in suits]
        rng = random.Random(self._hand_seed)
        rng.shuffle(self.deck)

    def get_player_view(self, player_name: str) -> Dict[str, Any]:
        """
        Hero-centric state view used by shared encoders and parity checks.
        This keeps the production table as the source of truth while exposing
        the extra context the training environment needs to mirror.
        """
        player = next((p for p in self.players if p.name == player_name), None)
        if player is None:
            raise ValueError(f"Unknown player: {player_name}")

        opponent = next((p for p in self.players if p.name != player_name), None)
        if opponent is None:
            raise ValueError("PokerTable.get_player_view() requires at least two players")

        return {
            "hole_cards": list(player.hand),
            "community_cards": list(self.community_cards),
            "pot": int(self.pot),
            "current_bet": int(self.current_bet),
            "player_stack": int(player.chips),
            "opponent_stack": int(opponent.chips),
            "player_current_bet": int(player.current_bet),
            "opponent_current_bet": int(opponent.current_bet),
            "to_call": max(0, int(self.current_bet) - int(player.current_bet)),
            "stage": self.betting_round.value,
            "big_blind": int(self.big_blind),
            "small_blind": int(self.small_blind),
            "on_button": bool(player.seat == self.dealer_seat),
            "legal_actions": self.get_valid_actions(player_name),
            "legal_action_mask": self.get_legal_action_mask(player_name),
        }

    def get_legal_action_mask(self, player_name: str) -> List[float]:
        """Return the shared 5-action legal mask for a given player."""
        try:
            from backend.core.action_abstraction import legal_action_mask
        except ImportError:
            from core.action_abstraction import legal_action_mask

        player = next((p for p in self.players if p.name == player_name), None)
        if player is None:
            raise ValueError(f"Unknown player: {player_name}")

        mask = legal_action_mask(
            pot=self.pot,
            current_bet=self.current_bet,
            player_stack=player.chips,
            player_current_bet=player.current_bet,
            big_blind=self.big_blind,
        )
        return mask.astype(float).tolist()

    def get_game_state(self) -> Dict:
        """Get current game state - MAIN STATE METHOD"""
        return {
            "table_id": self.table_id,
            "pot": self.pot,
            "current_bet": self.current_bet,
            "community_cards": self.community_cards,
            "betting_round": self.betting_round.value,
            "current_player": self.players[self.current_player_idx].name if self.hand_active else None,
            "hand_active": self.hand_active,
            "dealer_seat": self.dealer_seat,
            "button_player": self.players[self.dealer_seat].name if self.players and self.dealer_seat >= 0 else None,
            "small_blind": self.small_blind,
            "big_blind": self.big_blind,
            "buy_in": self.buy_in,
            "players": [
                {
                    "name": p.name,
                    "chips": p.chips,
                    "current_bet": p.current_bet,
                    "folded": p.folded,
                    "all_in": p.all_in,
                    "is_bot": p.is_bot,
                    "seat": p.seat,
                    "to_call": max(0, self.current_bet - p.current_bet),
                    "on_button": p.seat == self.dealer_seat,
                }
                for p in self.players
            ],
            "legal_actions": {
                p.name: self.get_valid_actions(p.name)
                for p in self.players
                if not p.folded and not p.all_in
            },
            "legal_action_masks": {
                p.name: self.get_legal_action_mask(p.name)
                for p in self.players
                if not p.folded and not p.all_in
            },
        }

    def get_state(self) -> Dict:
        """Compatibility alias for get_game_state() - used by server.py"""
        state = self.get_game_state()

        # Add extra fields for server.py compatibility
        state["phase"] = "betting" if self.hand_active else "end"
        state["hands"] = {p.name: p.hand for p in self.players}
        state["chips"] = {p.name: p.chips for p in self.players}
        state["community"] = self.community_cards
        state["big_blind"] = self.big_blind
        state["small_blind"] = self.small_blind

        return state

    @property
    def hands(self) -> Dict[str, List[str]]:
        """Compatibility property for server.py"""
        return {p.name: p.hand for p in self.players}

    @property
    def phase(self) -> str:
        """Compatibility property for server.py"""
        return "betting" if self.hand_active else "end"

    @property
    def bots(self) -> Dict[int, object]:
        """Compatibility property for server.py bot access"""
        return {p.seat: p.bot_instance for p in self.players if p.is_bot and p.bot_instance}

    @property
    def current_actor_index(self) -> int:
        """Compatibility property for server.py"""
        return self.current_player_idx

    def _get_next_actor_index(self) -> int:
        """Get next actor index, skipping inactive players"""
        idx = (self.current_player_idx + 1) % len(self.players)
        checked = 0
        while checked < len(self.players):
            player = self.players[idx]
            if not player.folded and not player.all_in:
                return idx
            idx = (idx + 1) % len(self.players)
            checked += 1
        return -1  # No active players

    def get_valid_actions(self, player_name: str) -> List[str]:
        """Get list of valid actions for a player"""
        player = next((p for p in self.players if p.name == player_name), None)
        if not player or player.folded or player.all_in:
            return []

        actions = ["fold"]

        if player.current_bet == self.current_bet:
            actions.append("check")
        else:
            if player.chips > 0:
                actions.append("call")

        if player.chips >= self.current_bet * 2 - player.current_bet:
            actions.append("raise")
        elif player.chips > 0:
            actions.append("raise")  # All-in raise

        return actions


class TableManager:
    """Manages multiple poker tables"""

    def __init__(self):
        self.tables: Dict[str, PokerTable] = {}

    def create_table(self, table_id: str, players: List[str] = None,
                    options: Dict = None, **kwargs) -> PokerTable:
        """Create a new table with players and bots"""
        options = options or {}

        variant = options.get("variant", "no-limit")
        small_blind = options.get("small_blind", 10)
        big_blind = options.get("big_blind", 20)
        buy_in = options.get("buy_in", 1000)
        difficulty = options.get("difficulty", "medium")

        table = PokerTable(
            table_id=table_id,
            variant=variant,
            small_blind=small_blind,
            big_blind=big_blind,
            buy_in=buy_in
        )

        if players:
            for player_name in players:
                is_bot = player_name != "You"

                if is_bot:
                    try:
                        try:
                            from backend.bots import create_bot
                        except ImportError:
                            from bots import create_bot
                        bot_instance = create_bot(player_name, difficulty)
                    except Exception as e:
                        logger.error(f"Failed to create bot: {e}")
                        bot_instance = None

                    table.add_player(
                        name=player_name,
                        is_bot=True,
                        bot_difficulty=difficulty,
                        bot_instance=bot_instance
                    )
                else:
                    table.add_player(name=player_name, is_bot=False)

        self.tables[table_id] = table
        logger.info(f"✅ Created table {table_id} with {len(players or [])} players")
        return table

    def get_table(self, table_id: str) -> Optional[PokerTable]:
        """Get a table by ID"""
        return self.tables.get(table_id)

    def remove_table(self, table_id: str) -> None:
        """Remove a table"""
        if table_id in self.tables:
            del self.tables[table_id]

    def get_table_state(self, table_id: str) -> Dict:
        """Get state for old server.py compatibility"""
        table = self.get_table(table_id)
        if not table:
            return {"error": "Table not found"}

        return table.get_state()

    def join_table(self, table_id: str, player_name: str) -> bool:
        """Join table (compatibility with old server)"""
        table = self.get_table(table_id)
        if not table:
            return False
        return True

    def player_action(self, table_id: str, player_name: str, action_str: str) -> Dict:
        """Process action (compatibility wrapper)"""
        table = self.get_table(table_id)
        if not table:
            return {"ok": False, "msg": "Table not found"}

        return table.player_action(player_name, action_str)
