"""
Tests for core/game.py — verifies Fix 4 (seeded deck) and Fix 5 (dealer rotation).
"""
import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.game import PokerTable


def make_table():
    t = PokerTable(table_id="test")
    t.add_player("Alice", is_bot=False)
    t.add_player("Bob", is_bot=False)
    return t


# ─────────────────────────────────────────────
# Fix 5: Dealer rotation
# ─────────────────────────────────────────────

def test_dealer_rotates_between_hands():
    """Dealer seat must change after each hand."""
    t = make_table()

    seat_before = t.dealer_seat
    t.start_hand()
    # End the hand by folding
    current = t.players[t.current_player_idx].name
    t.process_action(current, "fold")

    seat_after = t.dealer_seat
    # Start second hand
    t.start_hand()
    seat_second = t.dealer_seat

    assert seat_second != seat_before, (
        f"Dealer should rotate but stayed at seat {seat_before}"
    )


def test_dealer_rotates_cyclically():
    """After N hands in a 2-player game, dealer should alternate correctly."""
    t = make_table()
    seats = []

    for _ in range(4):
        t.start_hand()
        seats.append(t.dealer_seat)
        # End hand immediately
        current = t.players[t.current_player_idx].name
        t.process_action(current, "fold")

    # In 2-player game, dealer should alternate: 0,1,0,1 or 1,0,1,0
    for i in range(1, len(seats)):
        assert seats[i] != seats[i - 1], (
            f"Dealer did not rotate at hand {i}: {seats}"
        )


# ─────────────────────────────────────────────
# Fix 4: Reproducible deck
# ─────────────────────────────────────────────

def test_same_seed_same_deck():
    """Same seed must produce same card order."""
    t1 = make_table()
    t2 = make_table()

    # Force same seed
    t1._hand_seed = 99
    t2._hand_seed = 99

    t1._create_deck()
    t2._create_deck()

    assert t1.deck == t2.deck, "Same seed must produce identical deck order"


def test_different_seed_different_deck():
    """Different seeds should (almost always) produce different card order."""
    t = make_table()

    t._hand_seed = 1
    t._create_deck()
    deck_a = t.deck[:]

    t._hand_seed = 2
    t._create_deck()
    deck_b = t.deck[:]

    assert deck_a != deck_b, "Different seeds should produce different deck order"


def test_hand_seed_increments():
    """_hand_seed must increment on each call to start_hand."""
    t = make_table()
    seed_before = t._hand_seed

    t.start_hand()
    assert t._hand_seed == seed_before + 1

    current = t.players[t.current_player_idx].name
    t.process_action(current, "fold")

    t.start_hand()
    assert t._hand_seed == seed_before + 2


# ─────────────────────────────────────────────
# Existing sanity checks
# ─────────────────────────────────────────────

def test_start_hand_sets_correct_blinds():
    t = make_table()
    state = t.start_hand()
    assert state["pot"] == 30, f"Expected pot=30 (SB10+BB20), got {state['pot']}"


def test_fold_ends_hand():
    t = make_table()
    t.start_hand()
    current = t.players[t.current_player_idx].name
    t.process_action(current, "fold")
    assert not t.hand_active


def test_deck_has_52_cards():
    t = make_table()
    t._create_deck()
    assert len(t.deck) == 52
    assert len(set(t.deck)) == 52, "Deck has duplicate cards"


def test_get_player_view_exposes_parity_fields():
    t = make_table()
    t.start_hand()
    view = t.get_player_view("Alice")
    assert set(
        [
            "pot",
            "current_bet",
            "player_stack",
            "opponent_stack",
            "player_current_bet",
            "opponent_current_bet",
            "to_call",
            "on_button",
            "legal_action_mask",
        ]
    ).issubset(view.keys())
    assert len(view["legal_action_mask"]) == 5
