try:
    from treys import Card, Evaluator
except ImportError:
    from backend.treys import Card, Evaluator

try:
    from core.hand_evaluator import compare_hands, evaluate_hand
except ImportError:
    from backend.core.hand_evaluator import compare_hands, evaluate_hand


EVALUATOR = Evaluator()


def _treys_cards(cards):
    return [Card.new(card) for card in cards]


def _treys_compare(hole_a, hole_b, board):
    score_a = EVALUATOR.evaluate(_treys_cards(board), _treys_cards(hole_a))
    score_b = EVALUATOR.evaluate(_treys_cards(board), _treys_cards(hole_b))
    if score_a < score_b:
        return 1
    if score_a > score_b:
        return -1
    return 0


def _our_compare(hole_a, hole_b, board):
    rank_a = evaluate_hand(hole_a, board)
    rank_b = evaluate_hand(hole_b, board)
    if rank_a > rank_b:
        return 1
    if rank_a < rank_b:
        return -1
    return 0


def test_rank_order_matches_treys_ground_truth():
    cases = [
        (["As", "Ks"], ["9s", "8s"], ["Qs", "Js", "Ts", "2d", "3c"]),
        (["Ah", "Ac"], ["Kh", "Qh"], ["Ad", "Ks", "Kd", "2h", "8h"]),
        (["Qh", "Qc"], ["Jh", "Jc"], ["Qs", "Jd", "2s", "5h", "9c"]),
        (["Ah", "Jh"], ["Ks", "Qs"], ["2h", "5h", "9h", "3c", "7d"]),
        (["9c", "8d"], ["Ah", "Ad"], ["7s", "6h", "5c", "2d", "Qd"]),
        (["7c", "7d"], ["As", "Kd"], ["7s", "2h", "4c", "9d", "Qd"]),
        (["Kh", "Kc"], ["Qh", "Qc"], ["2s", "2d", "9c", "5h", "3d"]),
        (["Ah", "Qd"], ["Js", "Jd"], ["Ac", "7h", "4s", "9d", "2c"]),
        (["As", "Td"], ["Kc", "Qd"], ["2h", "7c", "9s", "Jd", "3h"]),
        (["Ac", "Kd"], ["Qc", "Jd"], ["9s", "7h", "4d", "3c", "2s"]),
    ]

    for hole_a, hole_b, board in cases:
        assert _our_compare(hole_a, hole_b, board) == _treys_compare(hole_a, hole_b, board)
        assert compare_hands(hole_a, hole_b, board) == _treys_compare(hole_a, hole_b, board)


def test_royal_flush_beats_straight_flush():
    board = ["Qs", "Js", "Ts", "2d", "3c"]
    assert evaluate_hand(["As", "Ks"], board) > evaluate_hand(["9s", "8s"], board)


def test_full_house_beats_flush():
    board = ["Ad", "Ks", "Kd", "2h", "8h"]
    assert evaluate_hand(["Ah", "Ac"], board) > evaluate_hand(["Kh", "Qh"], board)


def test_two_pair_beats_one_pair():
    board = ["2s", "2d", "9c", "5h", "3d"]
    assert evaluate_hand(["Kh", "Kc"], board) > evaluate_hand(["Qh", "Qc"], board)


def test_high_card_comparison_works():
    board = ["9s", "7h", "4d", "3c", "2s"]
    assert evaluate_hand(["Ac", "Kd"], board) > evaluate_hand(["Qc", "Jd"], board)


def test_identical_hands_return_tie():
    board = ["As", "Ks", "Qs", "Js", "Ts"]
    first = evaluate_hand(["2c", "3d"], board)
    second = evaluate_hand(["4h", "5c"], board)
    assert first == second
    assert compare_hands(["2c", "3d"], ["4h", "5c"], board) == 0
