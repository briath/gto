import json
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.decision_json_adapter import parse_decision_json
from app.core.kb_seed_pack import generate_seed_situations, load_seed_config, run_seed_pack
from app.db.repositories import (
    create_or_get_solver_config_version,
    get_solver_config_version,
    list_batch_solve_items,
    list_knowledge_base_builds,
    list_solution_records,
    list_spot_packs,
)
from app.models.schemas import SolverSettings
from app.db.session import SessionLocal
from app.main import app


client = TestClient(app)
ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"
MASS_CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_1000.json"
MASS_NEXT_CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_next_1000.json"
MASS_DEEP_CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_deep_1000.json"
READY_JSON = ROOT / "examples" / "decision_json" / "btn_vs_bb_flop_ready.json"


def test_seed_config_loads_and_generates_expected_spots():
    config = load_seed_config(str(CONFIG))
    spots = generate_seed_situations(config)

    assert config["scope_id"] == "btn_vs_bb_flop_seed_v1"
    assert len(spots) == len(config["stack_depths_bb"]) * len(config["board_sets"]) * len(config["hero_hands"])
    assert all(spot.situation.street.value == "flop" for spot in spots)


def test_mass_seed_config_generates_expected_spots():
    config = load_seed_config(str(MASS_CONFIG))
    spots = generate_seed_situations(config)

    assert config["scope_id"] == "btn_vs_bb_flop_mass_1000_v1"
    assert len(spots) == 1000
    assert len({tuple(spot.situation.board_cards) for spot in spots}) == 50
    assert all(spot.situation.street.value == "flop" for spot in spots)


def test_next_mass_seed_config_uses_different_board_page():
    current = generate_seed_situations(load_seed_config(str(MASS_CONFIG)))
    next_page = generate_seed_situations(load_seed_config(str(MASS_NEXT_CONFIG)))

    assert len(next_page) == 1000
    assert next_page[0].situation.board_cards != current[0].situation.board_cards


def test_deep_mass_seed_config_generates_deep_stack_spots():
    config = load_seed_config(str(MASS_DEEP_CONFIG))
    spots = generate_seed_situations(config)

    assert len(spots) == 1000
    assert {spot.tags["stack_depth_bb"] for spot in spots} == {75.0, 100.0, 125.0, 150.0, 200.0}


def test_seed_preview_does_not_create_solutions():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        result = run_seed_pack(db, config, mode="preview", limit=3)
        solutions = list_solution_records(db)

    assert result.generated_count == 3
    assert result.solved_count == 0
    assert len(result.spot_ids) == 3
    assert solutions == []


def test_seed_solve_creates_done_solutions_and_is_idempotent():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        first = run_seed_pack(db, config, mode="solve", limit=2)
        second = run_seed_pack(db, config, mode="solve", limit=2)

    assert first.generated_count == 2
    assert first.solved_count == 2
    assert first.failed_count == 0
    assert second.skipped_existing_count == 2


def test_seed_build_creates_pack_batch_and_kb_build_idempotently():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        first = run_seed_pack(db, config, mode="build", limit=4)
        second = run_seed_pack(db, config, mode="build", limit=4)
        builds = list_knowledge_base_builds(db)
        packs = list_spot_packs(db)
        items = list_batch_solve_items(db, first.batch_id)

    assert first.generated_count == 4
    assert first.build_id
    assert first.pack_id
    assert first.batch_id
    assert first.queued_count == 4
    assert len(builds) == 1
    assert len(packs) == 1
    assert len(items) == 4
    assert second.build_id == first.build_id
    assert second.skipped_existing_count == 4


def test_seed_run_build_creates_solution_through_batch_runner():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        result = run_seed_pack(db, config, mode="run-build", limit=2, run_items=1)
        solutions = list_solution_records(db)
        items = list_batch_solve_items(db, result.batch_id)

    assert result.build_id
    assert result.done_count == 1
    assert result.queued_count == 1
    assert len(solutions) == 1
    assert len([item for item in items if item.status == "done"]) == 1


def test_seed_build_accepts_solver_kind_override():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        result = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        solver_config = get_solver_config_version(db, result.config_id)

    assert result.solver_kind == "texas_solver"
    assert solver_config is not None
    assert solver_config.solver_kind == "texas_solver"


def test_seed_inventory_mode_reports_build_quality_counts():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        run_seed_pack(db, config, mode="run-build", limit=2, run_items=1)
        inventory = run_seed_pack(db, config, mode="inventory")

    assert inventory.mode == "inventory"
    assert inventory.done_count == 1
    assert inventory.queued_count == 1
    assert inventory.metadata["builds"][0]["planned_count"] == 2
    assert inventory.metadata["builds"][0]["demo_count"] >= 1


def test_seed_build_accepts_existing_config_id_override():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        existing = create_or_get_solver_config_version(db, SolverSettings(max_iteration=7), "tiny real", "texas_solver", "test")
        existing_config_id = existing.config_id
        result = run_seed_pack(db, config, mode="build", limit=1, config_id=existing_config_id)

    assert result.config_id == existing_config_id
    assert result.solver_kind == "texas_solver"


def test_direct_seed_solve_rejects_real_solver_config():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        with pytest.raises(ValueError, match="run-build"):
            run_seed_pack(db, config, mode="solve", limit=1, solver_kind="texas_solver")


def test_strict_real_run_build_blocks_when_runtime_falls_back(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_ENABLED", raising=False)
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        with pytest.raises(ValueError, match="Strict real"):
            run_seed_pack(db, config, mode="run-build", limit=1, run_items=1, solver_kind="texas_solver", strict_real=True)


def test_non_strict_real_build_still_creates_queue_when_runtime_falls_back(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_ENABLED", raising=False)
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        result = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver", strict_real=True)

    assert result.solver_kind == "texas_solver"
    assert result.queued_count == 1


def test_decision_from_json_returns_library_after_seed():
    config = load_seed_config(str(CONFIG))
    payload = json.loads(READY_JSON.read_text(encoding="utf-8"))
    payload["allow_mock_fallback"] = False
    payload["auto_queue"] = False
    payload["allow_similar"] = False
    parsed = parse_decision_json(payload)
    assert parsed.valid is True

    with SessionLocal() as db:
        run_seed_pack(db, config, mode="solve", limit=64)

    response = client.post("/decision/from-json", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["source"] == "library"
    assert body["best_action"] is not None


def test_seed_inventory_endpoint_reports_seeded_solutions():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        run_seed_pack(db, config, mode="solve", limit=1)

    response = client.get("/knowledge-base/seed/inventory")

    assert response.status_code == 200
    body = response.json()
    assert body["configs"][0]["scope_id"] == config["scope_id"]
    assert body["done_count"] >= 1
    assert body["demo_count"] >= 1


def test_seed_inventory_endpoint_reports_seed_builds():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        run_seed_pack(db, config, mode="build", limit=3)

    response = client.get("/knowledge-base/seed/inventory")

    assert response.status_code == 200
    body = response.json()
    assert body["build_count"] == 1
    assert body["build_planned_count"] == 3
    assert body["build_queued_count"] == 3


def test_seed_build_endpoint_creates_build():
    response = client.post(
        "/knowledge-base/seed/build",
        json={"config_path": str(CONFIG), "mode": "build", "limit": 2},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "build"
    assert body["build_id"]
    assert body["queued_count"] == 2


def test_seed_build_endpoint_accepts_solver_kind():
    response = client.post(
        "/knowledge-base/seed/build",
        json={"config_path": str(CONFIG), "mode": "build", "limit": 1, "solver_kind": "texas_solver"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["solver_kind"] == "texas_solver"
    assert body["config_id"]


def test_solver_runtime_status_endpoint_reports_fallback(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_ENABLED", raising=False)
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)

    response = client.get("/solver/runtime-status")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["will_use_real_solver"] is False
    assert body["selected_adapter"] == "ExternalSolverAdapter"


def test_seed_build_endpoint_strict_real_blocks_fallback(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_ENABLED", raising=False)
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)

    response = client.post(
        "/knowledge-base/seed/build",
        json={"config_path": str(CONFIG), "mode": "run-build", "limit": 1, "run_items": 1, "solver_kind": "texas_solver", "strict_real": True},
    )

    assert response.status_code == 400
    assert "Strict real" in response.json()["detail"]


def test_seed_cli_preview_outputs_counts():
    completed = subprocess.run(
        [sys.executable, "scripts/seed_kb_mvp.py", "--config", str(CONFIG), "--mode", "preview", "--limit", "2"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["mode"] == "preview"
    assert body["generated_count"] == 2


def test_seed_cli_build_outputs_build_ids():
    completed = subprocess.run(
        [sys.executable, "scripts/seed_kb_mvp.py", "--config", str(CONFIG), "--mode", "build", "--limit", "2"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["mode"] == "build"
    assert body["generated_count"] == 2
    assert body["build_id"]
    assert body["batch_id"]


def test_seed_cli_inventory_outputs_builds():
    subprocess.run(
        [sys.executable, "scripts/seed_kb_mvp.py", "--config", str(CONFIG), "--mode", "build", "--limit", "2"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    completed = subprocess.run(
        [sys.executable, "scripts/seed_kb_mvp.py", "--config", str(CONFIG), "--mode", "inventory"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["mode"] == "inventory"
    assert body["metadata"]["builds"]
