import json
from pathlib import Path

from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_bundle_audit import audit_remote_solver_directory
from app.core.remote_solver_bundle import export_remote_solver_bundle
from app.db.session import SessionLocal


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_remote_bundle_audit_reports_active_reservation(tmp_path):
    config = load_seed_config(str(CONFIG))
    bundle_path = tmp_path / "bundle.json"
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=1, worker_id="audit-worker")
        report = audit_remote_solver_directory(db, tmp_path)

    assert report["bundle_count"] == 1
    assert report["active_bundle_count"] == 1
    assert report["bundles"][0]["state"] == "active"
    assert report["bundles"][0]["reserved_count"] == 1
    assert report["bundles"][0]["revision_compatible"] is True


def test_remote_bundle_audit_marks_old_exporter_revision_incompatible(tmp_path):
    config = load_seed_config(str(CONFIG))
    bundle_path = tmp_path / "bundle.json"
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=1)
        export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=1, worker_id="old-worker")
        payload = json.loads(bundle_path.read_text(encoding="utf-8"))
        payload.pop("solver_exporter_revision")
        bundle_path.write_text(json.dumps(payload), encoding="utf-8")
        report = audit_remote_solver_directory(db, tmp_path)

    assert report["incompatible_artifact_count"] == 1
    assert report["bundles"][0]["state"] == "incompatible_bundle"
    assert report["bundles"][0]["revision_compatible"] is False
