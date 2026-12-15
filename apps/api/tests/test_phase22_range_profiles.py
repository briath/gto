import json

from fastapi.testclient import TestClient

from app.core.range_profiles import get_range_profile, list_range_profiles
from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def create_config(name="phase22"):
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


def test_range_profiles_endpoint_returns_filterable_profiles():
    all_profiles = client.get("/spot-packs/range-profiles")
    turn_profiles = client.get(
        "/spot-packs/range-profiles",
        params={"street": "turn", "position_family": "BTN_vs_BB", "action_line_tag": "turn_barrel"},
    )

    assert all_profiles.status_code == 200
    assert turn_profiles.status_code == 200
    assert len(all_profiles.json()) >= 6
    assert all(item["street"] == "turn" for item in turn_profiles.json())
    assert all("turn_barrel" in item["action_line_tags"] for item in turn_profiles.json())


def test_range_profile_registry_filters():
    profiles = list_range_profiles(street="river", position_family="BTN_vs_BB", action_line_tag="river_probe")

    assert profiles
    assert all(profile.street == "river" for profile in profiles)
    assert all("river_probe" in profile.action_line_tags for profile in profiles)


def test_preview_includes_range_profile_metadata():
    config = create_config("phase22 preview")
    response = client.post(
        "/spot-packs/preview",
        json={
            "name": "Phase 22 preview",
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
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
    )

    assert response.status_code == 200
    body = response.json()
    item = body["items"][0]
    assert item["range_profile_id"] == "btn_vs_bb_srp_turn_after_cbet_call"
    assert item["range_profile_name"]
    assert "turn_barrel" in item["range_profile_tags"]
    assert body["quality"]["range_profile_distribution"]["btn_vs_bb_srp_turn_after_cbet_call"] > 0


def test_generated_pack_uses_range_profile_config_and_batch_filter():
    base_config = create_config("phase22 base")
    profile = get_range_profile("btn_vs_bb_srp_turn_after_cbet_call")
    assert profile is not None

    generated = client.post(
        "/spot-packs/generate",
        json={
            "name": "Phase 22 range profile pack",
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": base_config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair", "air"],
            "runout_textures": ["overcard"],
            "max_boards": 4,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "range_profile_id": profile.profile_id,
        },
    )

    assert generated.status_code == 200
    pack = generated.json()["pack"]
    assert pack["config_id"] != base_config["config_id"]

    configs = client.get("/spot-library/configs").json()
    profiled_config = next(item for item in configs if item["config_id"] == pack["config_id"])
    settings = SolverSettings.model_validate_json(profiled_config["settings_json"])
    assert settings.ip_range == SolverSettings(ip_range=profile.ip_range).ip_range
    assert settings.oop_range == SolverSettings(oop_range=profile.oop_range).oop_range

    items = client.get(f"/spot-packs/{pack['pack_id']}/items", params={"limit": 1, "range_profile_id": profile.profile_id}).json()
    tags = json.loads(items[0]["tags_json"])
    assert tags["range_profile"] == profile.profile_id
    assert "turn_barrel" in tags["range_profile_tags"]

    quality = client.get(f"/spot-packs/{pack['pack_id']}/quality")
    assert quality.status_code == 200
    assert quality.json()["range_profile_distribution"][profile.profile_id] == pack["total_count"]

    batch = client.post(
        f"/spot-packs/{pack['pack_id']}/create-batch",
        json={"include_range_profile_ids": [profile.profile_id], "skip_existing": False},
    )
    assert batch.status_code == 200
    assert batch.json()["config_id"] == pack["config_id"]
    assert batch.json()["total_count"] == pack["total_count"]


def test_pack_without_range_profile_still_generates():
    config = create_config("phase22 default")
    generated = client.post(
        "/spot-packs/generate",
        json={
            "name": "Phase 22 default pack",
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
    pack = generated.json()["pack"]
    assert pack["config_id"] == config["config_id"]
    item = client.get(f"/spot-packs/{pack['pack_id']}/items", params={"limit": 1}).json()[0]
    tags = json.loads(item["tags_json"])
    assert tags["range_profile"] == ""
