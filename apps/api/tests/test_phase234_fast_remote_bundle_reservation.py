from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_solver_bundle import export_remote_solver_bundle
from app.db.repositories import get_batch_solve_job
from app.db.session import SessionLocal


def test_remote_bundle_refreshes_counts_once_after_bulk_reservation(tmp_path):
    config = load_seed_config("config/kb_seed/btn_vs_bb_flop_seed.json")
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=4)
        payload = export_remote_solver_bundle(db, build.batch_id, tmp_path / "bundle.json", max_items=3, worker_id="bulk")
        batch = get_batch_solve_job(db, build.batch_id)

    assert payload["task_count"] == 3
    assert batch.running_count == 3
    assert batch.queued_count == 1
