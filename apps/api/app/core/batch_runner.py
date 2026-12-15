from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.solver_quality import attach_quality_metadata
from app.db.repositories import (
    acquire_next_batch_item,
    create_or_update_solution_record,
    get_batch_solve_job,
    get_solver_config_version,
    get_spot_definition,
    mark_batch_finished,
    mark_batch_item_done,
    mark_batch_item_failed,
    mark_batch_running,
)
from app.models.schemas import BatchSolveRunRequest, PokerSituation, SolverSettings
from app.solvers.external_solver import SolverExecutionError
from app.solvers.registry import get_solver_adapter


def run_batch_solve(db: Session, batch_id: int, request: BatchSolveRunRequest, worker_id: str = "api-runner"):
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise ValueError(f"Batch not found: {batch_id}")
    if batch.status in {"paused", "cancelled"}:
        return batch
    config = get_solver_config_version(db, batch.config_id)
    if config is None:
        raise ValueError(f"Solver config not found: {batch.config_id}")

    settings = SolverSettings.model_validate_json(config.settings_json)
    adapter = get_solver_adapter()
    mark_batch_running(db, batch)

    processed = 0
    while processed < request.max_items:
        batch = get_batch_solve_job(db, batch_id)
        if batch is None:
            raise ValueError(f"Batch not found: {batch_id}")
        if batch.status in {"paused", "cancelled"}:
            break
        item = acquire_next_batch_item(db, batch, worker_id, request.retry_failed)
        if item is None:
            break
        if processed >= request.max_items:
            break
        try:
            spot = get_spot_definition(db, item.spot_id)
            if spot is None:
                raise ValueError(f"Spot not found: {item.spot_id}")
            situation = PokerSituation.model_validate_json(spot.situation_json)
            analysis = attach_quality_metadata(adapter.solve(situation, settings), situation)
            create_or_update_solution_record(db, item.spot_id, batch.config_id, analysis)
            mark_batch_item_done(db, item)
            batch = get_batch_solve_job(db, batch_id)
            if batch is not None:
                batch.last_processed_spot_id = item.spot_id
                db.commit()
        except (SolverExecutionError, ValueError) as exc:
            mark_batch_item_failed(db, item, str(exc))
            batch = get_batch_solve_job(db, batch_id)
            if batch is not None:
                batch.last_error = str(exc)
                batch.last_processed_spot_id = item.spot_id
                db.commit()
            if request.stop_on_error:
                break
        processed += 1

    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise ValueError(f"Batch not found: {batch_id}")
    return mark_batch_finished(db, batch)
