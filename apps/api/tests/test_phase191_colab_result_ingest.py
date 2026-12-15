from pathlib import Path

from app.core.colab_result_ingest import ingest_colab_result
from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_bundle_audit import audit_remote_solver_directory
from app.core.remote_solver_bundle import export_remote_solver_bundle, solve_remote_bundle
from app.db.session import SessionLocal
from app.solvers.external_solver import ExternalSolverAdapter


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_colab_ingest_imports_and_archives_result_for_audit(tmp_path):
    config = load_seed_config(str(CONFIG))
    bundle_path = tmp_path / "bundle.json"
    result_path = tmp_path / "pokerbot_remote_result.json"
    archive_dir = tmp_path / "archive"
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=1)
        bundle = export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=1, worker_id="ingest-worker")
        solve_remote_bundle(bundle_path, result_path, adapter=ExternalSolverAdapter())
        imported = ingest_colab_result(db, result_path, archive_dir)
        audit = audit_remote_solver_directory(db, tmp_path)

    assert imported["imported_count"] == 1
    assert Path(imported["archived_path"]).name == f"{bundle['bundle_id']}.json"
    assert audit["ready_result_count"] == 1
    assert audit["bundles"][0]["state"] == "result_ready"
