from evaluation.metrics import compute_metrics


def _sample_hand_results():
    return [
        {
            "winner": "bot_a",
            "bot_a_profit": 40,
            "bot_b_profit": -40,
            "pot": 60,
            "n_actions": 2,
            "went_to_showdown": False,
            "timed_out": False,
            "crashed": False,
            "illegal_action_count": 0,
            "action_log": [
                {
                    "actor_role": "bot_a",
                    "difficulty": "medium",
                    "street": "preflop",
                    "action": "raise",
                    "facing_raise": False,
                    "preflop_raise_count_before": 0,
                    "is_three_bet": False,
                },
                {
                    "actor_role": "bot_b",
                    "difficulty": "easy",
                    "street": "preflop",
                    "action": "fold",
                    "facing_raise": True,
                    "preflop_raise_count_before": 1,
                    "is_three_bet": False,
                },
            ],
        },
        {
            "winner": "bot_b",
            "bot_a_profit": -20,
            "bot_b_profit": 20,
            "pot": 40,
            "n_actions": 2,
            "went_to_showdown": False,
            "timed_out": False,
            "crashed": False,
            "illegal_action_count": 0,
            "action_log": [
                {
                    "actor_role": "bot_a",
                    "difficulty": "medium",
                    "street": "preflop",
                    "action": "call",
                    "facing_raise": False,
                    "preflop_raise_count_before": 0,
                    "is_three_bet": False,
                },
                {
                    "actor_role": "bot_b",
                    "difficulty": "easy",
                    "street": "preflop",
                    "action": "check",
                    "facing_raise": False,
                    "preflop_raise_count_before": 0,
                    "is_three_bet": False,
                },
            ],
        },
    ]


def test_metric_definitions_cover_behavior_and_robustness():
    metrics = compute_metrics(_sample_hand_results(), "bot_a", "bot_b")
    assert metrics["bot_a_win_rate"] == 0.5
    assert metrics["bot_b_win_rate"] == 0.5
    assert metrics["bot_a_raise_pct_decision"] == 0.5
    assert metrics["bot_a_vpip"] == 1.0
    assert metrics["bot_a_pfr"] == 0.5
    assert metrics["bot_b_fold_to_raise_pct"] == 1.0
    assert metrics["illegal_action_rate"] == 0.0
    assert metrics["timeout_rate"] == 0.0
    assert metrics["crash_rate"] == 0.0


def test_bb100_sign_follows_actual_chip_profit():
    metrics = compute_metrics(_sample_hand_results(), "bot_a", "bot_b")

    assert metrics["bot_a_total_profit"] == 20
    assert metrics["bot_b_total_profit"] == -20
    assert metrics["bot_a_bb100"] > 0
    assert metrics["bot_b_bb100"] < 0
    assert metrics["profit_leader_side"] == "bot_a"
    assert metrics["profit_leader_bb100"] == metrics["bot_a_bb100"]
    assert metrics["zero_sum_delta"] == 0
    assert metrics["zero_sum_ok"] is True
