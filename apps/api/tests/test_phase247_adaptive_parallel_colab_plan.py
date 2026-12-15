import json
from pathlib import Path

from app.core.adaptive_parallel_colab_plan import prepare_adaptive_parallel_colab_plan
from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.remote_solver_bundle import RESULT_SCHEMA, SOLVER_EXPORTER_REVISION
from app.db.session import SessionLocal


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_adaptive_parallel_plan_uses_archived_performance(tmp_path):
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    payload = {
        "schema": RESULT_SCHEMA,
        "solver_exporter_revision": SOLVER_EXPORTER_REVISION,
        "bundle_id": "sample",
        "result_count": 2,
        "done_count": 2,
        "failed_count": 0,
        "workers": 1,
        "solve_duration_seconds": 3600,
    }
    (archive_dir / "sample.json").write_text(json.dumps(payload), encoding="utf-8")

    with SessionLocal() as db:
        build = run_seed_pack(db, load_seed_config(str(CONFIG)), mode="build", limit=4)
        result = prepare_adaptive_parallel_colab_plan(
            db,
            directory=tmp_path,
            archive_dir=archive_dir,
            plan_id="adaptive",
            lane_count=1,
            hours=1,
            workers=1,
            utilization=1,
            fallback_seconds_per_item=1,
            batch_ids=[build.batch_id],
        )

    assert result["performance"]["conservative_cpu_seconds_per_item"] == 1800
    assert result["plan"]["items_per_lane"] == 2
