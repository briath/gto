import json

from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_bundle_audit import reclaim_expired_remote_solver_bundles
from app.core.remote_solver_bundle import export_remote_solver_bundle
from app.db.repositories import list_batch_solve_items
from app.db.session import SessionLocal


def test_reclaim_expired_remote_bundle_returns_tasks_to_queue(tmp_path):
    config = load_seed_config("config/kb_seed/btn_vs_bb_flop_seed.json")
    bundle_path = tmp_path / "expired.json"
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        bundle = export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=2, lease_minutes=60)
        bundle["lease_expires_at"] = "2020-01-01T00:00:00Z"
        bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
        result = reclaim_expired_remote_solver_bundles(db, tmp_path, grace_minutes=0)
        items = list_batch_solve_items(db, build.batch_id)

    assert result["reclaimed_bundle_count"] == 1
    assert result["released_task_count"] == 2
    assert [item.status for item in items] == ["queued", "queued"]
