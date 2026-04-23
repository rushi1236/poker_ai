import numpy as np

from core.state_encoder import (
    COMPACT_OBS_DIM,
    LEGACY_OBS_DIM,
    encode_compact_observation,
    encode_legacy_observation,
    stage_to_index,
)


def _sample_state():
    return {
        "hole_cards": ["Ah", "Kd"],
        "community_cards": ["2c", "3d", "4h"],
        "pot": 120,
        "current_bet": 40,
        "player_stack": 930,
        "opponent_stack": 910,
        "player_current_bet": 20,
        "opponent_current_bet": 40,
        "to_call": 20,
        "stage": "flop",
        "on_button": True,
        "legal_action_mask": [1, 1, 1, 1, 1],
    }


def test_encode_legacy_observation_shape():
    obs = encode_legacy_observation(_sample_state())
    assert obs.shape == (LEGACY_OBS_DIM,)
    assert np.all(obs >= 0.0) and np.all(obs <= 1.0)


def test_encode_compact_observation_shape():
    obs = encode_compact_observation(_sample_state())
    assert obs.shape == (COMPACT_OBS_DIM,)
    assert np.all(obs >= 0.0) and np.all(obs <= 1.0)


def test_compact_encoder_preserves_button_and_mask():
    obs = encode_compact_observation(_sample_state())
    assert obs[22] == 1.0
    np.testing.assert_array_equal(obs[23:28], np.ones(5, dtype=np.float32))


def test_stage_to_index_accepts_strings_ints_and_enums():
    class FakeRound:
        value = "turn"

    assert stage_to_index("preflop") == 0
    assert stage_to_index("river") == 3
    assert stage_to_index(2) == 2
    assert stage_to_index(FakeRound()) == 2
