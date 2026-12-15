import json
from pathlib import Path

import pytest

from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.parallel_colab_plan import prepare_parallel_colab_plan
from app.core.parallel_colab_rollover import rollover_parallel_colab_plan
from app.core.remote_solver_bundle import solve_remote_bundle
from app.db.session import SessionLocal
from app.solvers.external_solver import ExternalSolverAdapter


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_rollover_requires_all_results_then_reserves_next_wave(tmp_path):
    config = load_seed_config(str(CONFIG))
    archive_dir = tmp_path / "archive"
    current_plan_path = tmp_path / "round01.plan.json"
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=3)
        current = prepare_parallel_colab_plan(
            db,
            tmp_path,
            plan_id="round01",
            lane_count=1,
            hours=1,
            workers=1,
            seconds_per_item=3600,
            utilization=1,
            batch_ids=[build.batch_id],
        )
        with pytest.raises(ValueError, match="incomplete"):
            rollover_parallel_colab_plan(
                db,
                directory=tmp_path,
                archive_dir=archive_dir,
                current_plan_path=current_plan_path,
                next_plan_id="round02",
                batch_ids=[build.batch_id],
            )

        lane = current["lanes"][0]
        solve_remote_bundle(
            tmp_path / lane["bundle_file"],
            tmp_path / lane["expected_result_file"],
            adapter=ExternalSolverAdapter(),
        )
        rollover = rollover_parallel_colab_plan(
            db,
            directory=tmp_path,
            archive_dir=archive_dir,
            current_plan_path=current_plan_path,
            next_plan_id="round02",
            batch_ids=[build.batch_id],
        )

    assert rollover["completed_plan_id"] == "round01"
    assert rollover["next_plan"]["plan_id"] == "round02"
    assert rollover["next_plan"]["lanes"][0]["task_count"] == 1
    assert (tmp_path / rollover["next_plan"]["lanes"][0]["bundle_file"]).exists()


def test_rollover_rejects_partial_result_file(tmp_path):
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=3)
        current = prepare_parallel_colab_plan(
            db,
            tmp_path,
            plan_id="partial-round01",
            lane_count=1,
            hours=1,
            workers=1,
            seconds_per_item=1800,
            utilization=1,
            batch_ids=[build.batch_id],
        )
        lane = current["lanes"][0]
        result_path = tmp_path / lane["expected_result_file"]
        solve_remote_bundle(
            tmp_path / lane["bundle_file"],
            result_path,
            adapter=ExternalSolverAdapter(),
        )
        payload = json.loads(result_path.read_text(encoding="utf-8"))
        payload["results"] = payload["results"][:1]
        result_path.write_text(json.dumps(payload), encoding="utf-8")

        with pytest.raises(ValueError, match="expected 2 results, got 1"):
            rollover_parallel_colab_plan(
                db,
                directory=tmp_path,
                archive_dir=tmp_path / "archive",
                current_plan_path=tmp_path / "partial-round01.plan.json",
                next_plan_id="partial-round02",
                batch_ids=[build.batch_id],
            )
