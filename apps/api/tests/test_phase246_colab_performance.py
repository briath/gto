import json

from app.core.colab_performance import build_colab_performance_report
from app.core.remote_solver_bundle import RESULT_SCHEMA, SOLVER_EXPORTER_REVISION


def test_colab_performance_uses_only_complete_current_revision_results(tmp_path):
    valid = {
        "schema": RESULT_SCHEMA,
        "solver_exporter_revision": SOLVER_EXPORTER_REVISION,
        "bundle_id": "valid",
        "result_count": 100,
        "done_count": 100,
        "failed_count": 0,
        "workers": 2,
        "solve_duration_seconds": 6000,
    }
    stale = {**valid, "bundle_id": "stale", "solver_exporter_revision": "old"}
    partial = {**valid, "bundle_id": "partial", "done_count": 99}
    (tmp_path / "valid.json").write_text(json.dumps(valid), encoding="utf-8")
    (tmp_path / "stale.json").write_text(json.dumps(stale), encoding="utf-8")
    (tmp_path / "partial.json").write_text(json.dumps(partial), encoding="utf-8")

    report = build_colab_performance_report(
        tmp_path,
        hours=2,
        workers=2,
        utilization=0.85,
        fallback_seconds_per_item=100,
    )

    assert report["sample_count"] == 1
    assert report["median_cpu_seconds_per_item"] == 120
    assert report["recommendation"]["items_per_lane"] == 102
