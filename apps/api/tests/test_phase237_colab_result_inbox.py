import json
from pathlib import Path

from app.core.colab_result_inbox import ingest_colab_result_inbox
from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_solver_bundle import export_remote_solver_bundle, solve_remote_bundle
from app.db.session import SessionLocal
from app.solvers.external_solver import ExternalSolverAdapter


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_colab_result_inbox_imports_valid_files_and_rejects_old_revisions(tmp_path):
    config = load_seed_config(str(CONFIG))
    archive_dir = tmp_path / "archive"
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        for index in range(2):
            bundle_path = tmp_path / f"bundle-{index}.json"
            result_path = tmp_path / f"bundle-{index}.result.json"
            export_remote_solver_bundle(db, build.batch_id, bundle_path, max_items=1)
            solve_remote_bundle(bundle_path, result_path, adapter=ExternalSolverAdapter())
        stale_path = tmp_path / "bundle-1.result.json"
        stale = json.loads(stale_path.read_text(encoding="utf-8"))
        stale["solver_exporter_revision"] = "obsolete"
        stale_path.write_text(json.dumps(stale), encoding="utf-8")

        report = ingest_colab_result_inbox(
            db,
            inbox_dir=tmp_path,
            archive_dir=archive_dir,
        )
        repeated = ingest_colab_result_inbox(
            db,
            inbox_dir=tmp_path,
            archive_dir=archive_dir,
        )

    assert report["file_count"] == 2
    assert report["ingested_file_count"] == 1
    assert report["rejected_file_count"] == 1
    assert report["results"][1]["status"] == "rejected"
    assert "exporter revision is not current" in report["results"][1]["error"]
    assert len(list(archive_dir.glob("*.json"))) == 1
    assert repeated["already_archived_file_count"] == 1
    assert repeated["rejected_file_count"] == 1
