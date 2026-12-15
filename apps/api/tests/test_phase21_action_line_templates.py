import json

from fastapi.testclient import TestClient

from app.core.action_line_templates import get_action_line_template, list_action_line_templates
from app.core.position_families import build_heads_up_spot
from app.main import app


client = TestClient(app)


def create_config(name="phase21"):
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


def test_action_line_templates_endpoint_returns_filterable_templates():
    all_templates = client.get("/spot-packs/action-line-templates")
    turn_templates = client.get("/spot-packs/action-line-templates", params={"street": "turn", "position_family": "BTN_vs_BB"})

    assert all_templates.status_code == 200
    assert turn_templates.status_code == 200
    assert len(all_templates.json()) >= 4
    assert all(item["street"] == "turn" for item in turn_templates.json())


def test_action_line_template_builds_valid_poker_situation():
    template = get_action_line_template("turn_barrel_after_flop_call")
    situation = build_heads_up_spot(
        template.position_family,
        template.street,
        ["Qh", "7s", "3d", "Kc"],
        ["As", "Qs"],
        30,
        template.pot_size_bb,
        action_history=template.action_history,
        acting_position=template.acting_position,
        current_bet=template.current_bet_bb,
    )

    assert situation.street.value == "turn"
    assert situation.player_to_act == 0
    assert situation.pot_size == template.pot_size_bb
    assert len(situation.action_history) == len(template.action_history)


def test_preview_includes_node_path_and_action_line_metadata():
    config = create_config("phase21 preview")
    response = client.post(
        "/spot-packs/preview",
        json={
            "name": "Phase 21 preview",
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair"],
            "runout_textures": ["overcard"],
            "max_boards": 2,
            "max_runouts_per_board": 1,
            "hands_per_board": 1,
            "action_line_template_id": "turn_barrel_after_flop_call",
        },
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["node_path"] == "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN"
    assert "turn_barrel" in item["action_line_tags"]
    assert item["pot_size"] > 0
    assert item["acting_position"] == "BTN"


def test_generated_pack_quality_and_batch_filter_by_action_line():
    config = create_config("phase21 batch")
    generated = client.post(
        "/spot-packs/generate",
        json={
            "name": "Phase 21 action line pack",
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair", "air"],
            "runout_textures": ["overcard"],
            "max_boards": 4,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "turn_barrel_after_flop_call",
        },
    )
    assert generated.status_code == 200
    pack_id = generated.json()["pack"]["pack_id"]

    items = client.get(f"/spot-packs/{pack_id}/items", params={"limit": 1}).json()
    tags = json.loads(items[0]["tags_json"])
    assert "turn_barrel" in tags["action_line"]
    assert tags["node_path"] == "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN"

    quality = client.get(f"/spot-packs/{pack_id}/quality")
    assert quality.status_code == 200
    assert "turn_barrel" in quality.json()["action_line_distribution"]
    assert "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN" in quality.json()["node_path_distribution"]

    batch = client.post(
        f"/spot-packs/{pack_id}/create-batch",
        json={"include_action_line_tags": ["turn_barrel"], "skip_existing": False},
    )
    assert batch.status_code == 200
    assert batch.json()["total_count"] == generated.json()["pack"]["total_count"]


def test_default_pack_without_action_line_template_still_generates():
    config = create_config("phase21 default")
    generated = client.post(
        "/spot-packs/generate",
        json={
            "name": "Phase 21 default pack",
            "position_family": "BTN_vs_BB",
            "street": "flop",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["air"],
            "max_boards": 2,
            "hands_per_board": 1,
        },
    )

    assert generated.status_code == 200
    pack_id = generated.json()["pack"]["pack_id"]
    item = client.get(f"/spot-packs/{pack_id}/items", params={"limit": 1}).json()[0]
    tags = json.loads(item["tags_json"])
    assert tags["node_path"] == "BTN_vs_BB__flop__default_check_to_hero"


def test_list_action_line_templates_function_filters():
    templates = list_action_line_templates(street="river", position_family="BTN_vs_BB")
    assert templates
    assert all(template.street == "river" for template in templates)
