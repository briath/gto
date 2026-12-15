import json

from fastapi.testclient import TestClient

from app.core.position_families import build_heads_up_spot
from app.core.runout_generator import classify_runout_card, generate_river_runouts, generate_turn_runouts
from app.main import app


client = TestClient(app)


def create_config(name="phase20"):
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


def test_classify_runout_card_detects_core_tags():
    assert "overcard" in classify_runout_card(["Qh", "7s", "3d"], "Kc")
    assert "pairing_board" in classify_runout_card(["Qh", "7s", "3d"], "Qs")
    assert "flush_completing" in classify_runout_card(["Qh", "7h", "3d"], "2h")
    assert "blank" in classify_runout_card(["Qh", "7s", "3d"], "2c")


def test_turn_and_river_runout_generators_avoid_board_cards():
    flop = ["Qh", "7s", "3d"]
    turns = generate_turn_runouts(flop, ["blank", "overcard"], 4)
    assert len(turns) == 4
    assert all(len(board) == 4 and len(set(board)) == 4 for board, _tags in turns)
    assert all(not set(board[3:]).intersection(flop) for board, _tags in turns)

    rivers = generate_river_runouts(turns[0][0], ["blank", "overcard"], 4)
    assert len(rivers) == 4
    assert all(len(board) == 5 and len(set(board)) == 5 for board, _tags in rivers)


def test_turn_and_river_poker_situations_are_valid():
    turn = build_heads_up_spot("BTN_vs_BB", "turn", ["Qh", "7s", "3d", "2c"], ["As", "Qs"], 30, 9)
    river = build_heads_up_spot("BTN_vs_BB", "river", ["Qh", "7s", "3d", "2c", "Kh"], ["As", "Qs"], 30, 14)

    assert turn.street.value == "turn"
    assert len(turn.board_cards) == 4
    assert river.street.value == "river"
    assert len(river.board_cards) == 5


def test_turn_and_river_templates_generate_packs():
    config = create_config("phase20 templates")
    templates = client.get("/spot-packs/templates").json()
    turn_template = next(item for item in templates if item["street"] == "turn")
    river_template = next(item for item in templates if item["street"] == "river")

    turn_pack = client.post(
        "/spot-packs/generate-from-template",
        json={"template_id": turn_template["template_id"], "config_id": config["config_id"], "name": "Phase 20 turn"},
    )
    river_pack = client.post(
        "/spot-packs/generate-from-template",
        json={"template_id": river_template["template_id"], "config_id": config["config_id"], "name": "Phase 20 river"},
    )

    assert turn_pack.status_code == 200
    assert river_pack.status_code == 200
    assert turn_pack.json()["pack"]["street"] == "turn"
    assert river_pack.json()["pack"]["street"] == "river"
    assert turn_pack.json()["pack"]["total_count"] > 0
    assert river_pack.json()["pack"]["total_count"] > 0


def test_item_browser_and_runout_filtered_batch_work():
    config = create_config("phase20 browser")
    payload = {
        "name": "Phase 20 turn pack",
        "position_family": "BTN_vs_BB",
        "street": "turn",
        "config_id": config["config_id"],
        "stack_bb": 30,
        "pot_bb": 9,
        "board_textures": ["dry", "wet"],
        "hero_buckets": ["top_pair", "air"],
        "runout_textures": ["overcard", "blank"],
        "max_boards": 4,
        "max_runouts_per_board": 2,
        "hands_per_board": 2,
    }
    generated = client.post("/spot-packs/generate", json=payload)
    assert generated.status_code == 200
    pack_id = generated.json()["pack"]["pack_id"]

    items = client.get(f"/spot-packs/{pack_id}/items", params={"limit": 3, "street": "turn"})
    assert items.status_code == 200
    assert len(items.json()) == 3
    tags = json.loads(items.json()[0]["tags_json"])
    assert tags["street"] == "turn"

    quality = client.get(f"/spot-packs/{pack_id}/quality")
    assert quality.status_code == 200
    assert quality.json()["turn_count"] == generated.json()["pack"]["total_count"]
    assert quality.json()["runout_tag_distribution"]

    batch = client.post(
        f"/spot-packs/{pack_id}/create-batch",
        json={"include_runout_tags": ["overcard"], "street": "turn", "skip_existing": False},
    )
    assert batch.status_code == 200
    assert 0 < batch.json()["total_count"] <= generated.json()["pack"]["total_count"]
