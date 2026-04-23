# core/settlement.py
"""
Side-pot settlement helper.

Provides:
    distribute_pots(contributors, chooser) -> allocations dict

contributors: list of {"id": str, "committed": int}
chooser: callable(contributors_slice) -> list of winner ids (strings)

This implementation:
 - Builds side-pots by repeatedly taking the minimum remaining committed amount
   across contributors and forming a pot slice.
 - Calls chooser(...) for each slice to determine winner(s) eligible for that slice.
 - Splits each slice amount evenly among winners; any remainder goes to the earliest winner.
 - Returns allocations mapping id -> amount awarded.
"""
from typing import List, Dict, Callable, Any
import copy
import logging

logger = logging.getLogger(__name__)


def distribute_pots(contributors: List[Dict[str, Any]],
                    chooser: Callable[[List[Dict[str, Any]]], List[str]]) -> Dict[str, int]:
    """
    Distribute the total committed chips into main pot + side pots.

    Args:
        contributors: list of dicts {"id": str, "committed": int}
                      'committed' must be non-negative integers.
        chooser: function that accepts a list of contributors (same format)
                for a particular side-pot and returns list of winning ids for that pot.

    Returns:
        allocations: dict mapping player id -> chips won (ints).
    """
    # Defensive copy
    contribs = [ {"id": c["id"], "committed": int(c.get("committed", 0)) } for c in contributors ]
    allocations: Dict[str, int] = {c["id"]: 0 for c in contribs}

    # Quick exit
    total_committed = sum(c["committed"] for c in contribs)
    if total_committed == 0:
        return allocations

    # We'll operate on a working list sorted by committed ascending (stable)
    working = sorted(contribs, key=lambda x: x["committed"])

    # While there is still committed money to allocate
    while True:
        # Drop zero-commit contributors from the working set
        working = [w for w in working if w["committed"] > 0]
        if not working:
            break

        # The smallest committed amount defines the next slice
        smallest = working[0]["committed"]
        # Contributors who participate in this slice are everyone with committed > 0
        participants = working[:]  # shallow copy

        # Pot slice amount = smallest * number_of_participants
        pot_slice = smallest * len(participants)

        # Build slice_contributors (as chooser expects) with their committed BEFORE deduction.
        slice_contributors = [{"id": p["id"], "committed": p["committed"]} for p in participants]

        # Ask chooser who wins this slice
        try:
            winners = chooser(slice_contributors) or []
        except Exception as e:
            logger.exception("chooser function raised an exception; treating as no winners: %s", e)
            winners = []

        # Deduct smallest from each participant's committed amount
        for p in participants:
            # mutate the corresponding entry in working (we have same objects)
            p["committed"] -= smallest

        # If chooser returned no winners, fallback: split among participants
        if not winners:
            winners = [p["id"] for p in participants]

        # Only keep winners that are actually part of participants (defensive)
        participant_ids = [p["id"] for p in participants]
        winners = [w for w in winners if w in participant_ids]
        if not winners:
            # If after filtering no winners, fallback to participants again
            winners = participant_ids.copy()

        # Split pot_slice evenly among winners (integer division)
        per_winner = pot_slice // len(winners)
        remainder = pot_slice - per_winner * len(winners)

        # Add shares
        for wid in winners:
            allocations.setdefault(wid, 0)
            allocations[wid] += per_winner

        # Distribute remainder to the earliest winner who is present in participants order
        if remainder > 0:
            # pick earliest winner according to participants ordering
            earliest_winner = None
            for p in participants:
                if p["id"] in winners:
                    earliest_winner = p["id"]
                    break
            if earliest_winner is None:
                # fallback to first winner id
                earliest_winner = winners[0]
            allocations[earliest_winner] += remainder

    # Sanity check: allocations sum should equal total_committed
    allocated_total = sum(allocations.values())
    if allocated_total != total_committed:
        # Try to fix tiny discrepancies by adjusting allocation of first contributor
        diff = total_committed - allocated_total
        logger.warning("Settlement allocations sum mismatch (expected=%d allocated=%d). Adjusting by %d.",
                       total_committed, allocated_total, diff)
        # Add the diff to the first contributor id if exists
        if contributors:
            first_id = contributors[0]["id"]
            allocations.setdefault(first_id, 0)
            allocations[first_id] += diff

    return allocations
