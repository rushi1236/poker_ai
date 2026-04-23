from __future__ import annotations

from collections import defaultdict
from typing import Iterable


def _collect_actor_events(hand_results: Iterable[dict], actor_role: str) -> list[dict]:
    events: list[dict] = []
    for result in hand_results:
        for event in result.get("action_log", []) or []:
            if event.get("actor_role") == actor_role:
                events.append(event)
    return events


def _compute_from_events(events: list[dict]) -> dict:
    decision_count = len(events)
    if decision_count == 0:
        return {
            "decision_count": 0,
            "fold_pct_decision": 0.0,
            "check_pct_decision": 0.0,
            "call_pct_decision": 0.0,
            "raise_pct_decision": 0.0,
            "aggression_pct": 0.0,
            "aggression_factor": 0.0,
            "vpip": 0.0,
            "pfr": 0.0,
            "three_bet_pct": 0.0,
            "fold_to_raise_pct": 0.0,
        }

    folds = sum(1 for event in events if event.get("action") == "fold")
    checks = sum(1 for event in events if event.get("action") == "check")
    calls = sum(1 for event in events if event.get("action") == "call")
    raises = sum(1 for event in events if event.get("action") == "raise")

    preflop_events = [event for event in events if event.get("street") == "preflop"]
    vpip_actions = sum(
        1
        for event in preflop_events
        if event.get("action") in {"call", "raise"}
    )
    pfr_actions = sum(1 for event in preflop_events if event.get("action") == "raise")

    three_bet_opportunities = sum(
        1
        for event in preflop_events
        if event.get("facing_raise", False) and event.get("preflop_raise_count_before", 0) >= 1
    )
    three_bets = sum(1 for event in preflop_events if event.get("is_three_bet", False))

    fold_to_raise_opportunities = sum(1 for event in events if event.get("facing_raise", False))
    folds_to_raise = sum(
        1 for event in events if event.get("facing_raise", False) and event.get("action") == "fold"
    )

    aggressive_actions = raises
    aggression_pct = aggressive_actions / max(aggressive_actions + calls, 1)
    aggression_factor = aggressive_actions / max(calls, 1)

    return {
        "decision_count": decision_count,
        "fold_pct_decision": folds / decision_count,
        "check_pct_decision": checks / decision_count,
        "call_pct_decision": calls / decision_count,
        "raise_pct_decision": raises / decision_count,
        "aggression_pct": aggression_pct,
        "aggression_factor": aggression_factor,
        "vpip": vpip_actions / max(len(preflop_events), 1),
        "pfr": pfr_actions / max(len(preflop_events), 1),
        "three_bet_pct": three_bets / max(three_bet_opportunities, 1),
        "fold_to_raise_pct": folds_to_raise / max(fold_to_raise_opportunities, 1),
    }


def compute_behavior_metrics(hand_results: Iterable[dict], actor_role: str) -> dict:
    return _compute_from_events(_collect_actor_events(hand_results, actor_role))


def aggregate_behavior_by_difficulty(tournament_results: dict) -> dict:
    by_difficulty: dict[str, list[dict]] = defaultdict(list)
    for per_seed_results in tournament_results.values():
        for hand_results in per_seed_results.values():
            for result in hand_results:
                for event in result.get("action_log", []) or []:
                    difficulty = str(event.get("difficulty", "unknown"))
                    by_difficulty[difficulty].append(event)

    summary = {}
    for difficulty, events in by_difficulty.items():
        summary[difficulty] = _compute_from_events(events)
    return summary
