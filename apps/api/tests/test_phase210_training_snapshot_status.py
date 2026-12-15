import json

from app.core.training_snapshot_status import build_training_snapshot_status, clear_training_snapshot_invalidation
from app.db.models import SolutionRecord
from app.db.session import SessionLocal


def _add_solution(db, index: int):
    db.add(
        SolutionRecord(
            solution_id=f"solution-{index}",
            spot_id=f"spot-{index}",
            config_id="config",
            status="done",
            analysis_json="{}",
            quality_status="validated",
            ev_source="texas_solver_action_evs",
        )
    )
    db.commit()


def test_training_snapshot_status_reports_new_database_rows(tmp_path):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"row_count": 1, "created_at": "2026-01-01T00:00:00Z"}), encoding="utf-8")

    with SessionLocal() as db:
        _add_solution(db, 1)
        _add_solution(db, 2)
        report = build_training_snapshot_status(db, manifest)

    assert report["status"] == "snapshot_behind_database"
    assert report["database_validated_real_rows"] == 2
    assert report["snapshot_rows"] == 1
    assert report["row_gap"] == 1


def test_training_snapshot_status_reports_explicit_invalidation(tmp_path):
    manifest = tmp_path / "snapshot.manifest.json"
    manifest.write_text('{"row_count": 0}', encoding="utf-8")
    (tmp_path / "snapshot.invalidated.json").write_text('{"reason": "solver exporter changed"}', encoding="utf-8")

    with SessionLocal() as db:
        report = build_training_snapshot_status(db, manifest)

    assert report["status"] == "invalidated"
    assert report["invalidation"]["reason"] == "solver exporter changed"


def test_training_snapshot_invalidation_can_be_cleared_after_fresh_export(tmp_path):
    manifest = tmp_path / "snapshot.manifest.json"
    manifest.write_text('{"row_count": 0}', encoding="utf-8")
    marker = tmp_path / "snapshot.invalidated.json"
    marker.write_text('{"reason": "solver exporter changed"}', encoding="utf-8")

    assert clear_training_snapshot_invalidation(manifest) is True
    assert marker.exists() is False
    assert clear_training_snapshot_invalidation(manifest) is False
