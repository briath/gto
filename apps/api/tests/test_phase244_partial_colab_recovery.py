from pathlib import Path

from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.parallel_colab_plan import prepare_parallel_colab_plan, recover_partial_parallel_colab_plan
from app.core.remote_solver_bundle import solve_remote_bundle
from app.db.repositories import list_batch_solve_items
from app.db.session import SessionLocal
from app.solvers.external_solver import ExternalSolverAdapter


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_partial_colab_recovery_imports_present_lane_and_releases_missing_lane(tmp_path):
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=4)
        plan = prepare_parallel_colab_plan(
            db,
            tmp_path,
            plan_id="partial-recovery",
            lane_count=2,
            hours=1,
            workers=1,
            seconds_per_item=1800,
            utilization=1,
            batch_ids=[build.batch_id, build.batch_id],
        )
        present = plan["lanes"][0]
        solve_remote_bundle(
            tmp_path / present["bundle_file"],
            tmp_path / present["expected_result_file"],
            adapter=ExternalSolverAdapter(),
        )
        recovery = recover_partial_parallel_colab_plan(
            db,
            tmp_path,
            tmp_path / "partial-recovery.plan.json",
            tmp_path / "archive",
        )
        items = list_batch_solve_items(db, build.batch_id)

    assert recovery["ingested_lane_count"] == 1
    assert recovery["released_lane_count"] == 1
    assert [item.status for item in items] == ["done", "done", "queued", "queued"]
