from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=60).model_dump(mode="json"),
            "name": name,
            "solver_kind": "texas_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def _candidate():
    response = client.post(
        "/knowledge-base/branch-candidates",
        json={
            "candidate_branch": {
                "position_family": "BTN_vs_BB",
                "street": "flop",
                "stack_depth": "20bb",
                "action_line": "check_to_ip_single_raised_pot",
                "recommended_scope_name": "BTN vs BB Flop 20bb",
            },
            "priority": 60,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def test_candidate_promotion_presets_are_listed():
    response = client.get("/knowledge-base/branch-candidate-promotion-presets")

    assert response.status_code == 200
    presets = response.json()["presets"]
    preset_ids = {preset["preset_id"] for preset in presets}
    assert {"smoke", "small", "standard", "broad"}.issubset(preset_ids)
    smoke = next(preset for preset in presets if preset["preset_id"] == "smoke")
    assert smoke["overrides"]["max_boards"] == 1
    assert smoke["overrides"]["hands_per_board"] == 1


def test_candidate_promotion_preview_uses_preset():
    config = _config("phase60 smoke preview")
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"], "preset_id": "smoke"},
    )

    assert response.status_code == 200
    request = response.json()["spot_pack_request"]
    assert request["max_boards"] == 1
    assert request["hands_per_board"] == 1
    assert request["max_runouts_per_board"] == 1
    assert request["board_textures"] == ["dry"]
    assert request["hero_buckets"] == ["air"]


def test_candidate_promotion_explicit_overrides_win_over_preset():
    config = _config("phase60 override preview")
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"], "preset_id": "smoke", "max_boards": 2},
    )

    assert response.status_code == 200
    request = response.json()["spot_pack_request"]
    assert request["max_boards"] == 2
    assert request["hands_per_board"] == 1


def test_candidate_promotion_unknown_preset_is_rejected():
    config = _config("phase60 unknown preset")
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"], "preset_id": "missing"},
    )

    assert response.status_code == 422
    assert "Unknown promotion preset" in response.text


def test_candidate_promote_uses_preset_for_build_request():
    config = _config("phase60 promote")
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={"config_id": config["config_id"], "preset_id": "small", "auto_run": False},
    )

    assert response.status_code == 200
    body = response.json()
    request = body["preview"]["spot_pack_request"]
    assert request["max_boards"] == 3
    assert request["hands_per_board"] == 2
    assert request["board_textures"] == ["dry", "wet"]
    assert body["build"]["build"]["planned_count"] > 0
