from tools.compare_checkpoints import select_best_candidate


def test_select_best_candidate_prefers_higher_win_rate_then_bb100():
    comparison = {
        "candidates": {
            "hard_final": {
                "exists": True,
                "overall": {"bot_a_win_rate": 0.54, "bot_a_bb100": 6.0},
                "aggregated": {"bot_a_win_rate_std": 0.02},
            },
            "hard_best": {
                "exists": True,
                "overall": {"bot_a_win_rate": 0.58, "bot_a_bb100": 12.0},
                "aggregated": {"bot_a_win_rate_std": 0.01},
            },
        }
    }
    label, payload = select_best_candidate(comparison)
    assert label == "hard_best"
    assert payload["overall"]["bot_a_win_rate"] == 0.58
