from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_config(name="phase33"):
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


def test_kb_scopes_returns_starter_scope():
    response = client.get("/knowledge-base/scopes")

    assert response.status_code == 200
    body = response.json()
    assert body
    assert body[0]["scope_id"] == "kb_btn_bb_srp_flop_30bb_v1"
    assert body[0]["spot_pack_request"]["street"] == "flop"


def test_create_kb_build_creates_pack_batch_and_coverage():
    config = create_config("phase33 create")
    response = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
            "config_id": config["config_id"],
            "name": "Phase 33 KB create",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["build"]["build_id"]
    assert body["build"]["status"] == "batch_created"
    assert body["pack"]["pack_id"]
    assert body["batch"]["id"]
    assert body["build"]["planned_count"] == body["pack"]["total_count"]
    assert body["coverage"]["planned_count"] == body["pack"]["total_count"]
    assert body["coverage"]["board_texture_distribution"]
    assert body["coverage"]["hero_bucket_distribution"]
    assert body["coverage"]["action_line_distribution"]
    assert body["coverage"]["range_profile_distribution"]


def test_list_get_and_run_kb_build_updates_counts():
    config = create_config("phase33 run")
    created = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
            "config_id": config["config_id"],
            "name": "Phase 33 KB run",
        },
    ).json()
    build_id = created["build"]["build_id"]

    listed = client.get("/knowledge-base/builds")
    fetched = client.get(f"/knowledge-base/builds/{build_id}")
    ran = client.post(f"/knowledge-base/builds/{build_id}/run", json={"max_items": 2})

    assert listed.status_code == 200
    assert any(item["build"]["build_id"] == build_id for item in listed.json())
    assert fetched.status_code == 200
    assert fetched.json()["build"]["build_id"] == build_id
    assert ran.status_code == 200
    body = ran.json()
    assert body["build"]["solved_count"] >= 1
    assert body["coverage"]["solved_count"] >= 1
    assert body["coverage"]["solved_percent"] > 0
    assert body["batch"]["done_count"] >= 1


def test_invalid_kb_scope_returns_404():
    config = create_config("phase33 invalid")
    response = client.post(
        "/knowledge-base/builds",
        json={"scope_id": "missing_scope", "config_id": config["config_id"], "name": "Invalid"},
    )

    assert response.status_code == 404
