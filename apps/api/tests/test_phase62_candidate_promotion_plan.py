from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def _config(name: str):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=62).model_dump(mode="json"),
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
            "priority": 62,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate"]


def test_save_promotion_plan_persists_preset_overrides_and_notes():
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={
            "preset_id": "small",
            "overrides": {
                "max_boards": 3,
                "hands_per_board": 2,
                "board_textures": ["dry", "wet"],
            },
            "notes": "Use after smoke passes",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["promotion_preset_id"] == "small"
    assert body["promotion_overrides"]["max_boards"] == 3
    assert body["promotion_overrides"]["hands_per_board"] == 2
    assert body["promotion_overrides"]["board_textures"] == ["dry", "wet"]
    assert body["promotion_notes"] == "Use after smoke passes"


def test_candidate_read_and_list_return_saved_plan():
    candidate = _candidate()
    saved = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1}, "notes": "tiny check"},
    )
    assert saved.status_code == 200

    read_response = client.get(f"/knowledge-base/branch-candidates/{candidate['candidate_id']}")
    assert read_response.status_code == 200
    assert read_response.json()["promotion_preset_id"] == "smoke"

    list_response = client.get("/knowledge-base/branch-candidates")
    assert list_response.status_code == 200
    listed = next(item for item in list_response.json()["candidates"] if item["candidate_id"] == candidate["candidate_id"])
    assert listed["promotion_preset_id"] == "smoke"
    assert listed["promotion_overrides"]["max_boards"] == 1


def test_promotion_preview_without_overrides_uses_saved_plan():
    config = _config("phase62 saved preview")
    candidate = _candidate()
    saved = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={
            "preset_id": "small",
            "overrides": {"max_boards": 2, "hands_per_board": 1, "board_textures": ["dry"]},
            "notes": None,
        },
    )
    assert saved.status_code == 200

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"]},
    )

    assert response.status_code == 200
    request = response.json()["spot_pack_request"]
    assert request["max_boards"] == 2
    assert request["hands_per_board"] == 1
    assert request["board_textures"] == ["dry"]


def test_promotion_preview_explicit_overrides_win_over_saved_plan():
    config = _config("phase62 explicit preview")
    candidate = _candidate()
    saved = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={"preset_id": "smoke", "overrides": {"max_boards": 1}, "notes": None},
    )
    assert saved.status_code == 200

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-preview",
        json={"config_id": config["config_id"], "preset_id": "standard", "max_boards": 4},
    )

    assert response.status_code == 200
    request = response.json()["spot_pack_request"]
    assert request["max_boards"] == 4
    assert request["hands_per_board"] == 3


def test_save_promotion_plan_rejects_unknown_preset():
    candidate = _candidate()

    response = client.post(
        f"/knowledge-base/branch-candidates/{candidate['candidate_id']}/promotion-plan",
        json={"preset_id": "missing", "overrides": {"max_boards": 1}, "notes": None},
    )

    assert response.status_code == 422
    assert "Unknown promotion preset" in response.text
