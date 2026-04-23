"""
Integration tests for evaluation/ module.
Uses easy vs easy to avoid requiring PPO models.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bots.easy_bot import EasyBot
from evaluation.tournament import run_matchup, run_tournament
from evaluation.metrics import compute_metrics, aggregate_across_seeds
from evaluation.report import generate_report
import tempfile, json


def test_run_matchup_returns_correct_structure():
    """run_matchup returns list of dicts with required keys."""
    bot_a = EasyBot("bot_a")
    bot_b = EasyBot("bot_b")
    results = run_matchup(bot_a, bot_b, n_hands=20, seed=42)
    assert len(results) > 0
    required_keys = {"hand_num", "winner", "pot", "bot_a_profit",
                     "bot_b_profit", "n_actions", "went_to_showdown", "seed"}
    for r in results:
        assert required_keys.issubset(r.keys()), f"Missing keys: {required_keys - r.keys()}"


def test_profits_sum_to_zero():
    """Poker is zero-sum: bot_a_profit + bot_b_profit must equal 0 each hand."""
    bot_a = EasyBot("bot_a")
    bot_b = EasyBot("bot_b")
    results = run_matchup(bot_a, bot_b, n_hands=50, seed=42)
    for r in results:
        assert r["bot_a_profit"] + r["bot_b_profit"] == 0, (
            f"Hand {r['hand_num']}: profits don't sum to zero: "
            f"{r['bot_a_profit']} + {r['bot_b_profit']} = "
            f"{r['bot_a_profit'] + r['bot_b_profit']}"
        )


def test_compute_metrics_structure():
    """compute_metrics returns dict with all required fields."""
    bot_a = EasyBot("bot_a")
    bot_b = EasyBot("bot_b")
    results = run_matchup(bot_a, bot_b, n_hands=100, seed=42)
    metrics = compute_metrics(results, "bot_a", "bot_b")

    required = {
        "n_hands", "bot_a_win_rate", "bot_b_win_rate",
        "bot_a_bb100", "bot_b_bb100",
        "bot_a_win_rate_ci_low", "bot_a_win_rate_ci_high",
        "showdown_rate", "avg_pot", "avg_actions",
    }
    assert required.issubset(metrics.keys())


def test_win_rates_sum_to_one():
    """Win rates must sum to 1.0 (no draws counted separately)."""
    bot_a = EasyBot("bot_a")
    bot_b = EasyBot("bot_b")
    results = run_matchup(bot_a, bot_b, n_hands=100, seed=42)
    metrics = compute_metrics(results, "bot_a", "bot_b")
    total = metrics["bot_a_win_rate"] + metrics["bot_b_win_rate"]
    assert abs(total - 1.0) < 0.01, f"Win rates sum to {total}, expected ~1.0"


def test_ci_contains_win_rate():
    """95% CI must contain the observed win rate."""
    bot_a = EasyBot("bot_a")
    bot_b = EasyBot("bot_b")
    results = run_matchup(bot_a, bot_b, n_hands=200, seed=42)
    metrics = compute_metrics(results, "bot_a", "bot_b")
    wr = metrics["bot_a_win_rate"]
    assert metrics["bot_a_win_rate_ci_low"] <= wr <= metrics["bot_a_win_rate_ci_high"]


def test_run_tournament_structure():
    """run_tournament returns correct nested structure."""
    bot_a = EasyBot("easy_a")
    bot_b = EasyBot("easy_b")

    # Monkey-patch create_bot for this test
    import evaluation.tournament as t_mod
    original = getattr(t_mod, "create_bot", None)

    def mock_create_bot(name, difficulty):
        return EasyBot(name)

    t_mod.create_bot = mock_create_bot

    try:
        matchups = [("easy", "easy")]
        results = run_tournament(matchups, n_hands_per_matchup=30, seeds=[42, 99])
        assert "easy_vs_easy" in results
        assert "seed_42" in results["easy_vs_easy"]
        assert "seed_99" in results["easy_vs_easy"]
        assert len(results["easy_vs_easy"]["seed_42"]) > 0
    finally:
        if original is not None:
            t_mod.create_bot = original


def test_generate_report_creates_files():
    """generate_report writes both JSON and markdown files."""
    bot_a = EasyBot("easy_a")
    bot_b = EasyBot("easy_b")

    import evaluation.tournament as t_mod

    def mock_create_bot(name, difficulty):
        return EasyBot(name)

    original = getattr(t_mod, "create_bot", None)
    t_mod.create_bot = mock_create_bot

    try:
        matchups = [("easy", "easy")]
        tournament_results = run_tournament(
            matchups, n_hands_per_matchup=30, seeds=[42]
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = generate_report(tournament_results, tmpdir)
            assert os.path.exists(md_path), "Markdown report not created"
            json_path = md_path.replace(".md", ".json")
            assert os.path.exists(json_path), "JSON report not created"

            with open(json_path) as f:
                data = json.load(f)
            assert "matchups" in data
            assert "summary_table" in data
    finally:
        if original is not None:
            t_mod.create_bot = original


def test_no_hand_exceeds_action_limit():
    """No hand should exceed 200 actions (safety cap)."""
    bot_a = EasyBot("bot_a")
    bot_b = EasyBot("bot_b")
    results = run_matchup(bot_a, bot_b, n_hands=50, seed=42)
    for r in results:
        assert r["n_actions"] <= 200, (
            f"Hand {r['hand_num']} exceeded action limit: {r['n_actions']} actions"
        )
