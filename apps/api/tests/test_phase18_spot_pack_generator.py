import json

from fastapi.testclient import TestClient

from app.core.board_generator import classify_board_texture, generate_flop_boards
from app.core.hand_bucket_generator import classify_hero_hand, generate_hero_hands_for_board
from app.core.spot_pack_generator import build_btn_vs_bb_flop_spot, generate_spot_pack
from app.main import app
from app.models.schemas import PokerSituation, SpotPackGenerateRequest


client = TestClient(app)


def create_config(name="phase18"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": {
                "ip_range": "AA,AKs",
                "oop_range": "QQ,JTs",
                "bet_sizes": [0.33],
                "raise_sizes": [2.5],
                "max_iteration": 10,
            },
            "name": name,
            "solver_kind": "fake_external_solver",
        },
    )
    assert response.status_code == 200
    return response.json()


def test_board_texture_classifier_detects_core_flop_types():
    assert "dry" in classify_board_texture(["Ah", "7c", "2d"])
    assert "wet" in classify_board_texture(["Jh", "Th", "9s"])
    assert "paired" in classify_board_texture(["Kc", "Ks", "4d"])
    assert "monotone" in classify_board_texture(["Ah", "Jh", "6h"])
    assert "two_tone" in classify_board_texture(["Qh", "8h", "3c"])


def test_generate_flop_boards_returns_unique_valid_boards():
    boards = generate_flop_boards(["dry", "paired"], max_boards=10)

    assert len(boards) == 10
    assert len({",".join(board) for board in boards}) == 10
    assert all(len(board) == 3 for board in boards)
    assert all(len(set(board)) == 3 for board in boards)


def test_hero_hand_generator_avoids_board_cards_and_classifies_draws():
    board = ["Ah", "Jh", "6c"]
    hands = generate_hero_hands_for_board(board, ["flush_draw"], hands_per_board=3)

    assert len(hands) == 3
    for hero_cards, tags in hands:
        assert not set(hero_cards).intersection(board)
        assert "flush_draw" in tags
    assert "top_pair" in classify_hero_hand(["Ac", "7d"], board)


def test_spot_pack_generator_builds_valid_btn_vs_bb_flop_situations():
    params = SpotPackGenerateRequest(
        config_id="config_test",
        board_textures=["dry"],
        hero_buckets=["air"],
        max_boards=2,
        hands_per_board=1,
    )
    generated = generate_spot_pack(params)

    assert len(generated) == 2
    for item in generated:
        assert isinstance(item.situation, PokerSituation)
        assert item.situation.street.value == "flop"
        assert item.situation.players[0].position == "BTN"
        assert item.situation.players[1].position == "BB"


def test_build_btn_vs_bb_flop_spot_is_valid_poker_situation():
    situation = build_btn_vs_bb_flop_spot(["Qh", "7s", "3d"], ["As", "Qs"], 30, 6.5)

    assert situation.hero_cards == ["As", "Qs"]
    assert situation.board_cards == ["Qh", "7s", "3d"]
    assert situation.pot_size == 6.5


def test_spot_pack_api_generates_pack_and_creates_batch():
    config = create_config("phase18 api")
    payload = {
        "name": "Phase 18 API pack",
        "position_family": "BTN_vs_BB",
        "street": "flop",
        "config_id": config["config_id"],
        "stack_bb": 30,
        "pot_bb": 6.5,
        "board_textures": ["dry", "paired"],
        "hero_buckets": ["air", "top_pair"],
        "max_boards": 3,
        "hands_per_board": 2,
    }

    generated = client.post("/spot-packs/generate", json=payload)

    assert generated.status_code == 200
    summary = generated.json()
    assert summary["pack"]["total_count"] == len(summary["items"])
    assert summary["pack"]["total_count"] > 0
    assert json.loads(summary["items"][0]["board_cards_json"])

    batch = client.post(f"/spot-packs/{summary['pack']['pack_id']}/create-batch", json={})
    assert batch.status_code == 200
    assert batch.json()["total_count"] == summary["pack"]["total_count"]


def test_spot_pack_api_deduplicates_same_generation_params():
    config = create_config("phase18 dedupe")
    payload = {
        "name": "Phase 18 dedupe pack",
        "position_family": "BTN_vs_BB",
        "street": "flop",
        "config_id": config["config_id"],
        "board_textures": ["dry"],
        "hero_buckets": ["air"],
        "max_boards": 2,
        "hands_per_board": 1,
    }

    first = client.post("/spot-packs/generate", json=payload)
    second = client.post("/spot-packs/generate", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["pack"]["pack_id"] == second.json()["pack"]["pack_id"]
    assert len(first.json()["items"]) == len(second.json()["items"])
