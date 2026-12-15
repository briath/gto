from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=59).model_dump(mode="json"),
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
            "priority": 59,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def test_candidate_promotion_preview_uses_overrides():
    config = _config("phase59 preview")
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={
            "config_id": config["config_id"],
            "name": "Custom preview name",
            "max_boards": 2,
            "hands_per_board": 1,
            "max_runouts_per_board": 1,
            "board_textures": ["dry"],
            "hero_buckets": ["air"],
            "runout_textures": ["blank"],
            "action_line_tags": ["custom_line"],
            "range_profile_id": None,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["spot_pack_request"]["name"] == "Custom preview name"
    assert body["spot_pack_request"]["max_boards"] == 2
    assert body["spot_pack_request"]["hands_per_board"] == 1
    assert body["spot_pack_request"]["board_textures"] == ["dry"]
    assert body["spot_pack_request"]["hero_buckets"] == ["air"]
    assert body["spot_pack_request"]["action_line_tags"] == ["custom_line"]
    assert body["preview"]["quality"]["total_spots"] <= 2


def test_candidate_promote_uses_overrides_and_empty_lists_validate():
    config = _config("phase59 promote")
    candidate = _candidate()

    invalid = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"], "board_textures": []},
    )
    assert invalid.status_code == 422

    promoted = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promote",
        json={
            "config_id": config["config_id"],
            "name": "Custom promoted build",
            "max_boards": 1,
            "hands_per_board": 1,
            "board_textures": ["paired"],
            "hero_buckets": ["top_pair"],
            "runout_textures": ["blank"],
            "action_line_tags": ["check_to_ip_single_raised_pot"],
            "auto_run": False,
        },
    )
    assert promoted.status_code == 200
    body = promoted.json()
    assert body["build"]["build"]["name"] == "Custom promoted build"
    assert body["preview"]["spot_pack_request"]["max_boards"] == 1
    assert body["preview"]["spot_pack_request"]["hero_buckets"] == ["top_pair"]
