from pathlib import Path

from app.core.adaptive_parallel_colab_rollover import rollover_adaptive_parallel_colab_plan
from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.parallel_colab_plan import prepare_parallel_colab_plan
from app.core.remote_solver_bundle import solve_remote_bundle
from app.db.session import SessionLocal
from app.solvers.external_solver import ExternalSolverAdapter


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_adaptive_rollover_imports_complete_wave_and_reserves_next(tmp_path):
    archive_dir = tmp_path / "archive"
    with SessionLocal() as db:
        build = run_seed_pack(db, load_seed_config(str(CONFIG)), mode="build", limit=3)
        current = prepare_parallel_colab_plan(
            db,
            tmp_path,
            plan_id="adaptive-rollover-01",
            lane_count=1,
            hours=0.05,
            workers=1,
            seconds_per_item=180,
            utilization=1,
            batch_ids=[build.batch_id],
        )
        lane = current["lanes"][0]
        solve_remote_bundle(
            tmp_path / lane["bundle_file"],
            tmp_path / lane["expected_result_file"],
            adapter=ExternalSolverAdapter(),
        )
        rollover = rollover_adaptive_parallel_colab_plan(
            db,
            directory=tmp_path,
            archive_dir=archive_dir,
            current_plan_path=tmp_path / "adaptive-rollover-01.plan.json",
            next_plan_id="adaptive-rollover-02",
            batch_ids=[build.batch_id],
        )

    assert rollover["completed_plan_id"] == "adaptive-rollover-01"
    assert rollover["next_plan_id"] == "adaptive-rollover-02"
    assert rollover["next"]["performance"]["sample_count"] == 1
    assert rollover["next"]["plan"]["lanes"][0]["task_count"] == 1
