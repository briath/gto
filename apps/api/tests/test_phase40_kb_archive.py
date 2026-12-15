from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import SolverSettings


client = TestClient(app)


def create_demo_config(name="phase40 demo config"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": SolverSettings(ip_range="AA,AKs,AQs", oop_range="QQ,JTs,T9s", max_iteration=40).model_dump(mode="json"),
            "name": name,
            "solver_kind": "fake_external_solver",
            "solver_version": name,
        },
    )
    assert response.status_code == 200
    return response.json()


def create_and_run_demo_build():
    config = create_demo_config()
    created = client.post(
        "/knowledge-base/builds",
        json={
            "scope_id": "kb_btn_bb_srp_flop_30bb_v1",
            "config_id": config["config_id"],
            "name": "Phase 40 archived demo build",
        },
    )
    assert created.status_code == 200
    build = created.json()
    ran = client.post(f"/knowledge-base/builds/{build['build']['build_id']}/run", json={"max_items": 1})
    assert ran.status_code == 200
    return ran.json()


def real_answer_for_detail(detail):
    response = client.post(
        "/real-answer",
        json={
            "situation": detail["situation"],
            "settings": detail["settings"],
            "solver_kind": detail["config"]["solver_kind"],
            "solver_version": detail["config"]["solver_version"],
            "config_name": "phase40 real answer",
            "auto_queue": False,
            "allow_mock_fallback": False,
            "allow_similar": False,
        },
    )
    assert response.status_code == 200
    return response.json()


def test_archive_restore_updates_inventory_and_build_read():
    build = create_and_run_demo_build()
    build_id = build["build"]["build_id"]

    archived = client.post(f"/knowledge-base/builds/{build_id}/archive", json={})
    assert archived.status_code == 200
    assert archived.json()["build"]["is_archived"] == 1
    assert archived.json()["build"]["archived_at"] is not None

    inventory = client.get("/knowledge-base/inventory")
    assert inventory.status_code == 200
    body = inventory.json()
    archived_build = next(item for item in body["builds"] if item["build_id"] == build_id)
    assert archived_build["usage_status"] == "archived"
    assert build_id in body["archived_build_ids"]

    restored = client.post(f"/knowledge-base/builds/{build_id}/restore")
    assert restored.status_code == 200
    assert restored.json()["build"]["is_archived"] == 0
    assert restored.json()["build"]["archived_at"] is None


def test_real_answer_ignores_archived_only_solution():
    build = create_and_run_demo_build()
    build_id = build["build"]["build_id"]
    pack_id = build["build"]["pack_id"]
    config_id = build["build"]["config_id"]
    items = client.get(f"/spot-packs/{pack_id}/items", params={"limit": 1}).json()
    detail = client.get(f"/spot-library/spots/{items[0]['spot_id']}/detail", params={"config_id": config_id})
    assert detail.status_code == 200

    before_archive = real_answer_for_detail(detail.json())
    assert before_archive["status"] == "ready"
    assert before_archive["source"] == "library"

    archived = client.post(f"/knowledge-base/builds/{build_id}/archive", json={})
    assert archived.status_code == 200

    after_archive = real_answer_for_detail(detail.json())
    assert after_archive["status"] == "no_solution"
    assert after_archive["source"] == "none"


def test_archive_unknown_build_returns_404():
    response = client.post("/knowledge-base/builds/missing-build/archive", json={})

    assert response.status_code == 404
