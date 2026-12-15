from fastapi.testclient import TestClient

from app.core.hand_bucket_generator import classify_hero_hand
from app.core.position_families import POSITION_FAMILIES, build_heads_up_flop_spot
from app.main import app


client = TestClient(app)


def create_config(name="phase19"):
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


def pack_payload(config_id: str):
    return {
        "name": "Phase 19 filtered pack",
        "position_family": "SB_vs_BB",
        "street": "flop",
        "config_id": config_id,
        "stack_bb": 30,
        "pot_bb": 5.5,
        "board_textures": ["dry", "wet", "paired"],
        "hero_buckets": ["top_pair", "flush_draw", "air"],
        "max_boards": 6,
        "hands_per_board": 2,
    }


def test_templates_endpoint_returns_usable_templates():
    templates = client.get("/spot-packs/templates")

    assert templates.status_code == 200
    payload = templates.json()
    assert len(payload) >= 4
    assert {item["position_family"] for item in payload}.issuperset({"BTN_vs_BB", "SB_vs_BB"})


def test_each_position_family_builds_valid_flop_spot():
    for family_name, family in POSITION_FAMILIES.items():
        situation = build_heads_up_flop_spot(family_name, ["Qh", "7s", "3d"], ["As", "Qs"], 30, family.default_pot_bb)
        assert situation.hero_cards == ["As", "Qs"]
        assert situation.street.value == "flop"
        assert situation.players[0].position == family.hero_position
        assert situation.players[1].position == family.villain_position
        assert situation.button_seat == family.button_seat


def test_preview_does_not_persist_spot_pack():
    config = create_config("phase19 preview")
    before = client.get("/spot-packs").json()

    preview = client.post("/spot-packs/preview", json=pack_payload(config["config_id"]))

    after = client.get("/spot-packs").json()
    assert preview.status_code == 200
    assert preview.json()["quality"]["total_spots"] > 0
    assert before == after


def test_generate_from_template_creates_pack():
    config = create_config("phase19 template")
    templates = client.get("/spot-packs/templates").json()

    response = client.post(
        "/spot-packs/generate-from-template",
        json={"template_id": templates[0]["template_id"], "config_id": config["config_id"], "name": "Phase 19 template pack"},
    )

    assert response.status_code == 200
    assert response.json()["pack"]["name"] == "Phase 19 template pack"
    assert response.json()["pack"]["total_count"] > 0


def test_create_batch_from_pack_supports_tag_filters_and_quality_report():
    config = create_config("phase19 filters")
    generated = client.post("/spot-packs/generate", json=pack_payload(config["config_id"]))
    assert generated.status_code == 200
    pack_id = generated.json()["pack"]["pack_id"]

    quality = client.get(f"/spot-packs/{pack_id}/quality")
    assert quality.status_code == 200
    assert quality.json()["total_spots"] == generated.json()["pack"]["total_count"]
    assert "dry" in quality.json()["board_tag_distribution"] or "wet" in quality.json()["board_tag_distribution"]

    batch = client.post(
        f"/spot-packs/{pack_id}/create-batch",
        json={"include_hero_tags": ["top_pair"], "skip_existing": False},
    )

    assert batch.status_code == 200
    assert 0 < batch.json()["total_count"] <= generated.json()["pack"]["total_count"]


def test_new_hand_bucket_tags_are_reported():
    overcards = classify_hero_hand(["As", "Ks"], ["Qh", "7s", "3d"])
    draw = classify_hero_hand(["Jh", "Th"], ["Qh", "9s", "3d"])

    assert "overcards" in overcards
    assert "no_made_hand" in overcards
    assert "straight_draw" in draw
    assert any(tag in draw for tag in {"gutshot", "open_ended_straight_draw"})
