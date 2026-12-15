import json
from datetime import datetime

from app.core.stale_descendant_ev_recovery import STALE_EV_SOURCE, parse_utc_cutoff, recover_stale_descendant_evs
from app.db.models import BatchSolveItem, BatchSolveJob, SolutionRecord
from app.db.session import SessionLocal


def _solution(solution_id: str, *, node_path: str, updated_at: datetime) -> SolutionRecord:
    return SolutionRecord(
        solution_id=solution_id,
        spot_id=f"spot_{solution_id}",
        config_id="config",
        status="done",
        analysis_json=json.dumps({"metadata": {"quality_status": "validated", "ev_source": "texas_solver_action_evs"}}),
        quality_status="validated",
        node_path=node_path,
        ev_source="texas_solver_action_evs",
        updated_at=updated_at,
        finished_at=updated_at,
    )


def test_recovery_dry_run_does_not_modify_rows():
    with SessionLocal() as db:
        batch = BatchSolveJob(name="batch", config_id="config")
        db.add(batch)
        db.commit()
        db.refresh(batch)
        stale = _solution("stale", node_path="root/CHECK", updated_at=datetime(2026, 6, 1, 11, 0))
        db.add(stale)
        db.add(BatchSolveItem(batch_id=batch.id, spot_id=stale.spot_id, solution_id=stale.solution_id, status="done"))
        db.commit()

        report = recover_stale_descendant_evs(db, before=datetime(2026, 6, 1, 12, 0))

        assert report["mode"] == "dry_run"
        assert report["stale_solution_count"] == 1
        assert db.get(SolutionRecord, stale.id).status == "done"


def test_recovery_requeues_only_old_descendant_rows_and_preserves_audit_record():
    with SessionLocal() as db:
        batch = BatchSolveJob(name="batch", config_id="config")
        db.add(batch)
        db.commit()
        db.refresh(batch)
        stale = _solution("stale", node_path="root/CHECK", updated_at=datetime(2026, 6, 1, 11, 0))
        new = _solution("new", node_path="root/BET 2.000000", updated_at=datetime(2026, 6, 1, 13, 0))
        root = _solution("root", node_path="root", updated_at=datetime(2026, 6, 1, 11, 0))
        db.add_all([stale, new, root])
        db.commit()
        db.add_all(
            [
                BatchSolveItem(batch_id=batch.id, spot_id=stale.spot_id, solution_id=stale.solution_id, status="done"),
                BatchSolveItem(batch_id=batch.id, spot_id=new.spot_id, solution_id=new.solution_id, status="done"),
                BatchSolveItem(batch_id=batch.id, spot_id=root.spot_id, solution_id=root.solution_id, status="done"),
            ]
        )
        db.commit()

        report = recover_stale_descendant_evs(db, before=datetime(2026, 6, 1, 12, 0), apply=True)

        db.refresh(stale)
        items = {item.solution_id: item for item in db.query(BatchSolveItem).all()}
        metadata = json.loads(stale.analysis_json)["metadata"]
        assert report["stale_solution_count"] == 1
        assert report["requeued_item_count"] == 1
        assert stale.status == "stale"
        assert stale.ev_source == STALE_EV_SOURCE
        assert metadata["needs_resolve"] is True
        assert items["stale"].status == "queued"
        assert items["new"].status == "done"
        assert items["root"].status == "done"


def test_parse_utc_cutoff_normalizes_z_suffix():
    assert parse_utc_cutoff("2026-06-01T12:03:00Z") == datetime(2026, 6, 1, 12, 3)
