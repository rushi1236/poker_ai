import numpy as np

from core.action_abstraction import (
    ALL_IN,
    CHECK_CALL,
    RAISE_HALF_POT,
    RAISE_POT,
    abstract_action_to_table_move,
    legal_action_mask,
)


def test_legal_action_mask_when_facing_no_bet():
    mask = legal_action_mask(
        pot=30,
        current_bet=0,
        player_stack=990,
        player_current_bet=0,
        big_blind=20,
    )
    assert mask.shape == (5,)
    assert mask[0] == 0.0
    assert mask[CHECK_CALL] == 1.0
    assert mask[RAISE_HALF_POT] == 1.0
    assert mask[RAISE_POT] == 1.0
    assert mask[ALL_IN] == 1.0


def test_legal_action_mask_when_facing_bet():
    mask = legal_action_mask(
        pot=30,
        current_bet=20,
        player_stack=990,
        player_current_bet=10,
        big_blind=20,
    )
    np.testing.assert_array_equal(mask[:2], np.array([1.0, 1.0], dtype=np.float32))


def test_raise_targets_are_monotone():
    half_pot = abstract_action_to_table_move(
        RAISE_HALF_POT,
        pot=100,
        current_bet=20,
        player_stack=980,
        player_current_bet=10,
        big_blind=20,
    )
    pot_raise = abstract_action_to_table_move(
        RAISE_POT,
        pot=100,
        current_bet=20,
        player_stack=980,
        player_current_bet=10,
        big_blind=20,
    )
    jam = abstract_action_to_table_move(
        ALL_IN,
        pot=100,
        current_bet=20,
        player_stack=980,
        player_current_bet=10,
        big_blind=20,
    )
    assert half_pot["action"] == "raise"
    assert pot_raise["action"] == "raise"
    assert jam["action"] == "raise"
    assert half_pot["amount"] <= pot_raise["amount"] <= jam["amount"]


def test_check_call_maps_to_call_when_facing_bet():
    move = abstract_action_to_table_move(
        CHECK_CALL,
        pot=30,
        current_bet=20,
        player_stack=990,
        player_current_bet=10,
        big_blind=20,
    )
    assert move == {"action": "call", "amount": 10}
