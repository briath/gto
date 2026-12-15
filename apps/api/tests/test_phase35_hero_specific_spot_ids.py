from app.core.position_families import build_heads_up_flop_spot
from app.core.spot_library import build_spot_id


def test_spot_id_includes_hero_cards_for_solution_library():
    board = ["Qh", "7s", "3d"]
    first = build_heads_up_flop_spot("BTN_vs_BB", board, ["As", "Qs"], 30.0, 6.5)
    second = build_heads_up_flop_spot("BTN_vs_BB", board, ["Ah", "Kh"], 30.0, 6.5)

    first_id = build_spot_id(first)
    second_id = build_spot_id(second)

    assert first_id != second_id
    assert "asqs" in first_id
    assert "ahkh" in second_id
