from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.normalization import build_cache_key, normalize_situation, normalized_to_json
from app.core.spot_library import (
    build_config_id,
    build_solution_id,
    build_solver_config_hash,
    build_spot_id,
    build_spot_payload,
    solution_metadata,
)
from app.core.spot_pack_generator import GeneratedSpot, build_generation_params, build_pack_id
from app.db.models import (
    AdviceFixtureAuditEvent,
    AnalysisCache,
    BatchSolveItem,
    BatchSolveJob,
    DrillSession,
    DrillSessionItem,
    KnowledgeBaseBuild,
    KnowledgeBaseBranchCandidate,
    KnowledgeBaseCandidateAuditApproval,
    KnowledgeBaseEvent,
    MvpAlertNotification,
    MvpNotificationSchedulerState,
    MvpNotificationChannelConfig,
    MvpTelegramMessageRef,
    MvpRunEvent,
    MvpRunJob,
    MvpWorkerAlertEvent,
    MvpWorkerAlertState,
    MvpWorkerStatus,
    SolutionRecord,
    SolverConfigVersion,
    SolveJob,
    SpotDefinition,
    SpotPack,
    SpotPackItem,
    StudyMark,
    StudyReviewEvent,
)
from app.models.schemas import DecisionAnalysis, PokerSituation, SolverSettings, SpotPackGenerateRequest, StudyMarkCreate


def get_cached_analysis(db: Session, cache_key: str) -> Optional[AnalysisCache]:
    return db.scalar(select(AnalysisCache).where(AnalysisCache.cache_key == cache_key))


def read_analysis_from_cache(db: Session, cache_key: str) -> Optional[DecisionAnalysis]:
    row = get_cached_analysis(db, cache_key)
    if row is None:
        return None

    row.hit_count += 1
    row.last_used_at = datetime.utcnow()
    db.commit()
    db.refresh(row)

    analysis = DecisionAnalysis.model_validate(json.loads(row.analysis_json))
    return analysis.model_copy(update={"source": "cache"})


def save_analysis_to_cache(
    db: Session,
    situation: PokerSituation,
    analysis: DecisionAnalysis,
    settings: SolverSettings = None,
) -> AnalysisCache:
    cache_key = build_cache_key(situation, settings)
    normalized = normalize_situation(situation, settings)
    existing = get_cached_analysis(db, cache_key)
    if existing is not None:
        existing.analysis_json = analysis.model_dump_json()
        existing.situation_json = situation.model_dump_json()
        existing.normalized_key = normalized_to_json(normalized)
        existing.source = analysis.source
        existing.last_used_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing

    row = AnalysisCache(
        cache_key=cache_key,
        normalized_key=normalized_to_json(normalized),
        situation_json=situation.model_dump_json(),
        analysis_json=analysis.model_dump_json(),
        source=analysis.source,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def create_solve_job(
    db: Session,
    situation: PokerSituation,
    solver_name: str = "mock_solver",
    settings: SolverSettings = None,
) -> SolveJob:
    settings = settings or SolverSettings()
    row = SolveJob(
        cache_key=build_cache_key(situation, settings),
        situation_json=situation.model_dump_json(),
        settings_json=settings.model_dump_json(),
        status="queued",
        solver_name=solver_name,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_solve_job(db: Session, job_id: int) -> Optional[SolveJob]:
    return db.get(SolveJob, job_id)


def list_solve_jobs(db: Session) -> List[SolveJob]:
    return list(db.scalars(select(SolveJob).order_by(SolveJob.created_at.desc())).all())


def mark_job_running(db: Session, job: SolveJob) -> SolveJob:
    job.status = "running"
    job.started_at = datetime.utcnow()
    job.error = None
    db.commit()
    db.refresh(job)
    return job


def mark_job_done(db: Session, job: SolveJob) -> SolveJob:
    job.status = "done"
    job.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return job


def mark_job_failed(db: Session, job: SolveJob, error: str) -> SolveJob:
    job.status = "failed"
    job.error = error
    job.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    return job


def get_spot_definition(db: Session, spot_id: str) -> Optional[SpotDefinition]:
    return db.scalar(select(SpotDefinition).where(SpotDefinition.spot_id == spot_id))


def create_or_get_spot_definition(db: Session, situation: PokerSituation) -> SpotDefinition:
    spot_id = build_spot_id(situation)
    existing = get_spot_definition(db, spot_id)
    if existing is not None:
        return existing
    payload = build_spot_payload(situation)
    row = SpotDefinition(
        spot_id=spot_id,
        game=payload["game"],
        format=payload["format"],
        street=payload["street"],
        position_family=payload["position_family"],
        stack_depth_bb=payload["stack_depth_bb"],
        pot_type=payload["pot_type"],
        board_cards_json=json.dumps(payload["board_cards"], separators=(",", ":")),
        action_line=payload["action_line"],
        situation_json=situation.model_dump_json(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_spot_definitions(db: Session) -> List[SpotDefinition]:
    return list(db.scalars(select(SpotDefinition).order_by(SpotDefinition.created_at.desc())).all())


def get_solver_config_version(db: Session, config_id: str) -> Optional[SolverConfigVersion]:
    return db.scalar(select(SolverConfigVersion).where(SolverConfigVersion.config_id == config_id))


def create_or_get_solver_config_version(
    db: Session,
    settings: SolverSettings,
    name: str = "default",
    solver_kind: str = "texas_solver",
    solver_version: str = None,
) -> SolverConfigVersion:
    config_id = build_config_id(settings, solver_kind, solver_version)
    existing = get_solver_config_version(db, config_id)
    if existing is not None:
        return existing
    row = SolverConfigVersion(
        config_id=config_id,
        name=name,
        solver_kind=solver_kind,
        solver_version=solver_version,
        settings_hash=build_solver_config_hash(settings, solver_kind, solver_version),
        settings_json=settings.model_dump_json(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_solver_config_versions(db: Session) -> List[SolverConfigVersion]:
    return list(db.scalars(select(SolverConfigVersion).order_by(SolverConfigVersion.created_at.desc())).all())


def get_solution_record(db: Session, solution_id: str) -> Optional[SolutionRecord]:
    return db.scalar(select(SolutionRecord).where(SolutionRecord.solution_id == solution_id))


def create_or_update_solution_record(
    db: Session,
    spot_id: str,
    config_id: str,
    analysis: DecisionAnalysis,
    status: str = "done",
    error: str = None,
) -> SolutionRecord:
    solution_id = build_solution_id(spot_id, config_id)
    metadata = solution_metadata(analysis)
    existing = get_solution_record(db, solution_id)
    if existing is not None:
        existing.status = status
        existing.analysis_json = analysis.model_dump_json()
        existing.quality_status = metadata["quality_status"]
        existing.node_path = metadata["node_path"]
        existing.ev_source = metadata["ev_source"]
        existing.run_dir = metadata["run_dir"]
        existing.error = error
        existing.updated_at = datetime.utcnow()
        existing.finished_at = datetime.utcnow() if status in {"done", "failed"} else None
        db.commit()
        db.refresh(existing)
        return existing
    row = SolutionRecord(
        solution_id=solution_id,
        spot_id=spot_id,
        config_id=config_id,
        status=status,
        analysis_json=analysis.model_dump_json(),
        quality_status=metadata["quality_status"],
        node_path=metadata["node_path"],
        ev_source=metadata["ev_source"],
        run_dir=metadata["run_dir"],
        error=error,
        finished_at=datetime.utcnow() if status in {"done", "failed"} else None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_solution_records(db: Session) -> List[SolutionRecord]:
    return list(db.scalars(select(SolutionRecord).order_by(SolutionRecord.updated_at.desc())).all())


def create_advice_fixture_audit_event(
    db: Session,
    *,
    event_id: str,
    action: str,
    case_id: str,
    result_status: str,
    success: bool,
    seed_run_id: Optional[str] = None,
    cleanup_tag: Optional[str] = None,
    spot_id: Optional[str] = None,
    config_id: Optional[str] = None,
    solution_id: Optional[str] = None,
    reason: Optional[str] = None,
    cleanup_mode: Optional[str] = None,
    overwrite_existing: bool = False,
    debug_token_configured: bool = False,
    request_ip: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> AdviceFixtureAuditEvent:
    row = AdviceFixtureAuditEvent(
        event_id=event_id,
        action=action,
        case_id=case_id,
        seed_run_id=seed_run_id,
        cleanup_tag=cleanup_tag,
        spot_id=spot_id,
        config_id=config_id,
        solution_id=solution_id,
        result_status=result_status,
        success=success,
        reason=reason,
        cleanup_mode=cleanup_mode,
        overwrite_existing=overwrite_existing,
        debug_token_configured=debug_token_configured,
        request_ip=request_ip,
        user_agent=user_agent,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_advice_fixture_audit_events(
    db: Session,
    *,
    case_id: Optional[str] = None,
    seed_run_id: Optional[str] = None,
    action: Optional[str] = None,
    success: Optional[bool] = None,
    limit: int = 50,
) -> List[AdviceFixtureAuditEvent]:
    query = select(AdviceFixtureAuditEvent)
    if case_id:
        query = query.where(AdviceFixtureAuditEvent.case_id == case_id)
    if seed_run_id:
        query = query.where(AdviceFixtureAuditEvent.seed_run_id == seed_run_id)
    if action:
        query = query.where(AdviceFixtureAuditEvent.action == action)
    if success is not None:
        query = query.where(AdviceFixtureAuditEvent.success == success)
    query = query.order_by(AdviceFixtureAuditEvent.created_at.desc()).limit(limit)
    return list(db.scalars(query).all())


def get_spot_pack(db: Session, pack_id: str) -> Optional[SpotPack]:
    return db.scalar(select(SpotPack).where(SpotPack.pack_id == pack_id))


def list_spot_packs(db: Session) -> List[SpotPack]:
    return list(db.scalars(select(SpotPack).order_by(SpotPack.created_at.desc())).all())


def list_spot_pack_items(db: Session, pack_id: str) -> List[SpotPackItem]:
    return list(db.scalars(select(SpotPackItem).where(SpotPackItem.pack_id == pack_id).order_by(SpotPackItem.id)).all())


def create_or_get_spot_pack(
    db: Session,
    params: SpotPackGenerateRequest,
    generated_spots: List[GeneratedSpot],
) -> SpotPack:
    if get_solver_config_version(db, params.config_id) is None:
        raise ValueError(f"Solver config not found: {params.config_id}")
    pack_id = build_pack_id(params)
    existing = get_spot_pack(db, pack_id)
    if existing is not None:
        if list_spot_pack_items(db, pack_id):
            return existing
        row = existing
    else:
        row = SpotPack(
            pack_id=pack_id,
            name=params.name,
            description=params.description,
            spot_family="generated",
            street=params.street,
            position_family=params.position_family,
            config_id=params.config_id,
            generation_params_json=json.dumps(build_generation_params(params), sort_keys=True, separators=(",", ":")),
            total_count=0,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

    total_count = 0
    for generated in generated_spots:
        spot = create_or_get_spot_definition(db, generated.situation)
        tags = {
            "board": generated.board_tags,
            "hero": generated.hero_tags,
            "runout": generated.runout_tags,
            "street": generated.situation.street.value,
            "action_line": generated.action_line_tags,
            "node_path": generated.node_path,
            "range_profile": generated.range_profile_id,
            "range_profile_name": generated.range_profile_name,
            "range_profile_tags": generated.range_profile_tags,
        }
        db.add(
            SpotPackItem(
                pack_id=row.pack_id,
                spot_id=spot.spot_id,
                board_cards_json=json.dumps(generated.situation.board_cards, separators=(",", ":")),
                hero_cards_json=json.dumps(generated.situation.hero_cards, separators=(",", ":")),
                tags_json=json.dumps(tags, sort_keys=True, separators=(",", ":")),
            )
        )
        total_count += 1
    row.total_count = total_count
    db.commit()
    db.refresh(row)
    return row


def create_batch_solve_job(
    db: Session,
    name: str,
    spot_ids: List[str],
    config_id: str,
    skip_existing: bool = True,
) -> BatchSolveJob:
    config = get_solver_config_version(db, config_id)
    if config is None:
        raise ValueError(f"Solver config not found: {config_id}")
    missing_spot_ids = [spot_id for spot_id in spot_ids if get_spot_definition(db, spot_id) is None]
    if missing_spot_ids:
        raise ValueError(f"Spot not found: {missing_spot_ids[0]}")

    row = BatchSolveJob(name=name, config_id=config_id, status="queued")
    db.add(row)
    db.commit()
    db.refresh(row)

    for spot_id in spot_ids:
        solution_id = build_solution_id(spot_id, config_id)
        existing_solution = get_solution_record(db, solution_id)
        status = "skipped" if skip_existing and existing_solution is not None and existing_solution.status == "done" else "queued"
        db.add(
            BatchSolveItem(
                batch_id=row.id,
                spot_id=spot_id,
                solution_id=solution_id,
                status=status,
                finished_at=datetime.utcnow() if status == "skipped" else None,
            )
        )
    db.commit()
    refresh_batch_counts(db, row.id)
    refreshed = get_batch_solve_job(db, row.id)
    if refreshed is None:
        raise ValueError("Batch was not created")
    return refreshed


def get_batch_solve_job(db: Session, batch_id: int) -> Optional[BatchSolveJob]:
    return db.get(BatchSolveJob, batch_id)


def list_batch_solve_jobs(db: Session) -> List[BatchSolveJob]:
    return list(db.scalars(select(BatchSolveJob).order_by(BatchSolveJob.created_at.desc())).all())


def list_batch_solve_items(db: Session, batch_id: int) -> List[BatchSolveItem]:
    return list(db.scalars(select(BatchSolveItem).where(BatchSolveItem.batch_id == batch_id).order_by(BatchSolveItem.id)).all())


def refresh_batch_counts(db: Session, batch_id: int) -> None:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        return
    items = list_batch_solve_items(db, batch_id)
    batch.total_count = len(items)
    batch.queued_count = len([item for item in items if item.status == "queued"])
    batch.running_count = len([item for item in items if item.status == "running"])
    batch.done_count = len([item for item in items if item.status == "done"])
    batch.failed_count = len([item for item in items if item.status == "failed"])
    batch.skipped_count = len([item for item in items if item.status == "skipped"])
    batch.cancelled_count = len([item for item in items if item.status == "cancelled"])
    completed_count = batch.done_count + batch.failed_count + batch.skipped_count + batch.cancelled_count
    batch.progress_percent = round((completed_count / batch.total_count) * 100.0, 2) if batch.total_count else 0.0
    if batch.started_at and completed_count > 0:
        elapsed_seconds = max((datetime.utcnow() - batch.started_at).total_seconds(), 1.0)
        batch.items_per_minute = round((completed_count / elapsed_seconds) * 60.0, 4)
        remaining = batch.queued_count + batch.running_count
        batch.estimated_seconds_remaining = round((remaining / max(batch.items_per_minute, 0.0001)) * 60.0, 2) if remaining else 0.0
    else:
        batch.items_per_minute = None
        batch.estimated_seconds_remaining = None

    if batch.status == "cancelled":
        pass
    elif batch.status == "paused":
        if batch.running_count == 0 and batch.queued_count == 0:
            batch.status = _completed_batch_status(batch)
    elif batch.running_count > 0:
        batch.status = "running"
    elif batch.queued_count > 0:
        if batch.status not in {"running"}:
            batch.status = "queued"
    else:
        batch.status = _completed_batch_status(batch)
    db.commit()
    db.refresh(batch)


def _completed_batch_status(batch: BatchSolveJob) -> str:
    if batch.total_count == 0:
        return "queued"
    if batch.cancelled_count > 0 and batch.done_count == 0 and batch.failed_count == 0 and batch.skipped_count == 0:
        return "cancelled"
    if batch.failed_count > 0 and batch.done_count == 0 and batch.skipped_count == 0:
        return "failed"
    if batch.failed_count > 0:
        return "warning"
    if batch.cancelled_count > 0:
        return "cancelled"
    return "done"


def mark_batch_running(db: Session, batch: BatchSolveJob) -> BatchSolveJob:
    if batch.status in {"paused", "cancelled"}:
        db.refresh(batch)
        return batch
    batch.status = "running"
    batch.started_at = batch.started_at or datetime.utcnow()
    batch.finished_at = None
    batch.last_error = None
    db.commit()
    db.refresh(batch)
    return batch


def mark_batch_finished(db: Session, batch: BatchSolveJob) -> BatchSolveJob:
    refresh_batch_counts(db, batch.id)
    batch = get_batch_solve_job(db, batch.id) or batch
    batch.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(batch)
    return batch


def mark_batch_paused(db: Session, batch: BatchSolveJob) -> BatchSolveJob:
    if batch.status not in {"done", "failed", "warning", "cancelled"}:
        batch.status = "paused"
        db.commit()
        db.refresh(batch)
    return batch


def mark_batch_resumed(db: Session, batch: BatchSolveJob) -> BatchSolveJob:
    if batch.status == "paused":
        batch.status = "queued" if batch.queued_count > 0 else _completed_batch_status(batch)
        batch.finished_at = None if batch.status == "queued" else batch.finished_at
        db.commit()
        db.refresh(batch)
    return batch


def mark_batch_cancelled(db: Session, batch: BatchSolveJob) -> BatchSolveJob:
    now = datetime.utcnow()
    for item in list_batch_solve_items(db, batch.id):
        if item.status == "queued":
            item.status = "cancelled"
            item.finished_at = now
    batch.status = "cancelled"
    batch.finished_at = now
    db.commit()
    db.refresh(batch)
    refresh_batch_counts(db, batch.id)
    return get_batch_solve_job(db, batch.id) or batch


def retry_failed_batch_items(db: Session, batch: BatchSolveJob) -> BatchSolveJob:
    for item in list_batch_solve_items(db, batch.id):
        if item.status == "failed":
            item.status = "queued"
            item.error = None
            item.worker_id = None
            item.locked_at = None
            item.heartbeat_at = None
            item.started_at = None
            item.finished_at = None
    batch.status = "queued"
    batch.last_error = None
    batch.finished_at = None
    db.commit()
    db.refresh(batch)
    refresh_batch_counts(db, batch.id)
    return get_batch_solve_job(db, batch.id) or batch


def acquire_next_batch_item(
    db: Session,
    batch: BatchSolveJob,
    worker_id: str,
    retry_failed: bool = False,
    stale_after_seconds: int = 1800,
    refresh_counts: bool = True,
) -> Optional[BatchSolveItem]:
    if batch.status in {"paused", "cancelled", "done", "failed", "warning"}:
        return None
    reset_stale_running_items(db, batch.id, stale_after_seconds)
    statuses = ["queued"] + (["failed"] if retry_failed else [])
    item = db.scalar(
        select(BatchSolveItem)
        .where(BatchSolveItem.batch_id == batch.id, BatchSolveItem.status.in_(statuses))
        .order_by(BatchSolveItem.id)
    )
    if item is None:
        refresh_batch_counts(db, batch.id)
        return None
    return mark_batch_item_running(db, item, worker_id, refresh_counts=refresh_counts)


def reset_stale_running_items(db: Session, batch_id: int, stale_after_seconds: int = 1800) -> int:
    cutoff = datetime.utcnow() - timedelta(seconds=stale_after_seconds)
    reset_count = 0
    for item in list_batch_solve_items(db, batch_id):
        heartbeat = item.heartbeat_at or item.locked_at or item.started_at
        if item.status == "running" and heartbeat is not None and heartbeat < cutoff:
            item.status = "queued"
            item.worker_id = None
            item.locked_at = None
            item.heartbeat_at = None
            item.error = "Worker heartbeat expired; item returned to queue."
            reset_count += 1
    if reset_count:
        db.commit()
        refresh_batch_counts(db, batch_id)
    return reset_count


def mark_batch_item_running(db: Session, item: BatchSolveItem, worker_id: str = None, *, refresh_counts: bool = True) -> BatchSolveItem:
    now = datetime.utcnow()
    item.status = "running"
    item.error = None
    item.worker_id = worker_id
    item.attempt_count = (item.attempt_count or 0) + 1
    item.locked_at = now
    item.heartbeat_at = now
    item.started_at = now
    item.finished_at = None
    db.commit()
    db.refresh(item)
    if refresh_counts:
        refresh_batch_counts(db, item.batch_id)
    return item


def create_mvp_run_job(
    db: Session,
    *,
    batch_id: int,
    max_chunks: int,
    max_items_per_chunk: int,
    retry_failed: bool = False,
    stop_on_error: bool = False,
    stop_when_queue_empty: bool = True,
) -> MvpRunJob:
    row = MvpRunJob(
        batch_id=batch_id,
        status="queued",
        max_chunks=max_chunks,
        max_items_per_chunk=max_items_per_chunk,
        retry_failed=retry_failed,
        stop_on_error=stop_on_error,
        stop_when_queue_empty=stop_when_queue_empty,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    create_mvp_run_event(
        db,
        row,
        event_type="created",
        message="MVP run job created.",
        metadata={"max_chunks": max_chunks, "max_items_per_chunk": max_items_per_chunk},
    )
    return row


def create_mvp_run_event(
    db: Session,
    run: MvpRunJob,
    *,
    event_type: str,
    message: str,
    worker_id: Optional[str] = None,
    metadata: Optional[dict] = None,
) -> MvpRunEvent:
    row = MvpRunEvent(
        run_id=run.id,
        batch_id=run.batch_id,
        worker_id=worker_id,
        event_type=event_type,
        message=message,
        metadata_json=json.dumps(metadata or {}, sort_keys=True),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    db.refresh(run)
    return row


def list_mvp_run_events(db: Session, run_id: int, limit: int = 100) -> List[MvpRunEvent]:
    return list(
        db.scalars(
            select(MvpRunEvent)
            .where(MvpRunEvent.run_id == run_id)
            .order_by(MvpRunEvent.created_at.asc(), MvpRunEvent.id.asc())
            .limit(max(1, min(int(limit), 500)))
        ).all()
    )


def list_recent_mvp_run_events(db: Session, limit: int = 100, event_type: Optional[str] = None) -> List[MvpRunEvent]:
    statement = select(MvpRunEvent).order_by(MvpRunEvent.created_at.desc(), MvpRunEvent.id.desc()).limit(max(1, min(int(limit), 500)))
    if event_type:
        statement = (
            select(MvpRunEvent)
            .where(MvpRunEvent.event_type == event_type)
            .order_by(MvpRunEvent.created_at.desc(), MvpRunEvent.id.desc())
            .limit(max(1, min(int(limit), 500)))
        )
    return list(db.scalars(statement).all())


def is_mvp_run_cancel_requested(run: MvpRunJob) -> bool:
    return bool(getattr(run, "cancel_requested", False))


def get_mvp_run_job(db: Session, run_id: int) -> Optional[MvpRunJob]:
    return db.get(MvpRunJob, run_id)


def list_mvp_run_jobs(db: Session, limit: int = 20) -> List[MvpRunJob]:
    return list(db.scalars(select(MvpRunJob).order_by(MvpRunJob.created_at.desc()).limit(limit)).all())


def list_queued_mvp_run_jobs(db: Session, limit: int = 20) -> List[MvpRunJob]:
    return list(
        db.scalars(
            select(MvpRunJob)
            .where(MvpRunJob.status == "queued")
            .order_by(MvpRunJob.created_at.asc())
            .limit(limit)
        ).all()
    )


def claim_next_mvp_run_job(db: Session, worker_id: str, lease_seconds: int = 120) -> Optional[MvpRunJob]:
    now = datetime.utcnow()
    run = db.scalar(
        select(MvpRunJob)
        .where(MvpRunJob.status == "queued")
        .where(or_(MvpRunJob.claimed_by.is_(None), MvpRunJob.claim_expires_at.is_(None), MvpRunJob.claim_expires_at < now))
        .order_by(MvpRunJob.created_at.asc())
    )
    if run is None:
        return None
    return _claim_mvp_run_job(db, run, worker_id, lease_seconds, now)


def claim_specific_mvp_run_job(db: Session, run_id: int, worker_id: str, lease_seconds: int = 120) -> Optional[MvpRunJob]:
    now = datetime.utcnow()
    run = get_mvp_run_job(db, run_id)
    if run is None or run.status != "queued":
        return None
    if run.claimed_by and run.claimed_by != worker_id and run.claim_expires_at and run.claim_expires_at >= now:
        return None
    return _claim_mvp_run_job(db, run, worker_id, lease_seconds, now)


def _claim_mvp_run_job(db: Session, run: MvpRunJob, worker_id: str, lease_seconds: int, now: datetime) -> MvpRunJob:
    run.claimed_by = worker_id
    run.claimed_at = now
    run.heartbeat_at = now
    run.claim_expires_at = now + timedelta(seconds=max(1, int(lease_seconds)))
    run.attempt_count = (run.attempt_count or 0) + 1
    db.commit()
    db.refresh(run)
    create_mvp_run_event(
        db,
        run,
        event_type="claimed",
        message=f"MVP run job claimed by {worker_id}.",
        worker_id=worker_id,
        metadata={"lease_seconds": max(1, int(lease_seconds)), "attempt_count": run.attempt_count},
    )
    return run


def release_expired_mvp_run_claims(db: Session, now: Optional[datetime] = None) -> int:
    now = now or datetime.utcnow()
    expired = list(
        db.scalars(
            select(MvpRunJob)
            .where(MvpRunJob.status == "queued")
            .where(MvpRunJob.claimed_by.is_not(None))
            .where(MvpRunJob.claim_expires_at < now)
        ).all()
    )
    for run in expired:
        run.claimed_by = None
        run.claimed_at = None
        run.heartbeat_at = None
        run.claim_expires_at = None
    if expired:
        db.commit()
    return len(expired)


def list_stuck_mvp_run_jobs(db: Session, *, max_age_seconds: int = 300, limit: int = 50, now: Optional[datetime] = None) -> List[MvpRunJob]:
    now = now or datetime.utcnow()
    cutoff = now - timedelta(seconds=max(30, int(max_age_seconds)))
    candidates = list(
        db.scalars(
            select(MvpRunJob)
            .where(MvpRunJob.status.in_(["queued", "running"]))
            .order_by(MvpRunJob.created_at.asc())
            .limit(max(1, min(int(limit), 500)) * 4)
        ).all()
    )
    stuck: List[MvpRunJob] = []
    for run in candidates:
        claim_expired = run.claim_expires_at is not None and run.claim_expires_at < now
        heartbeat_stale = run.heartbeat_at is not None and run.heartbeat_at < cutoff
        unclaimed_running_stale = run.status == "running" and run.heartbeat_at is None and run.started_at is not None and run.started_at < cutoff
        if run.status == "queued":
            if run.claimed_by and claim_expired:
                stuck.append(run)
        elif claim_expired or heartbeat_stale or unclaimed_running_stale:
            stuck.append(run)
        if len(stuck) >= max(1, min(int(limit), 500)):
            break
    return stuck


def recover_mvp_run_to_queue(db: Session, run: MvpRunJob, reason: str) -> MvpRunJob:
    run.status = "queued"
    run.error = reason
    run.started_at = None
    run.finished_at = None
    run.claimed_by = None
    run.claimed_at = None
    run.heartbeat_at = None
    run.claim_expires_at = None
    db.commit()
    db.refresh(run)
    create_mvp_run_event(db, run, event_type="recovered", message=reason, metadata={"status": run.status})
    return run


def renew_mvp_run_claim(db: Session, run: MvpRunJob, lease_seconds: int = 120) -> MvpRunJob:
    now = datetime.utcnow()
    run.heartbeat_at = now
    run.claim_expires_at = now + timedelta(seconds=max(1, int(lease_seconds)))
    db.commit()
    db.refresh(run)
    return run


def renew_mvp_run_claim_for_worker(db: Session, run_id: int, worker_id: str, lease_seconds: int = 120) -> MvpRunJob:
    run = get_mvp_run_job(db, run_id)
    if run is None:
        raise RuntimeError(f"MVP run job {run_id} no longer exists")
    if run.claimed_by != worker_id:
        owner = run.claimed_by or "unclaimed"
        raise RuntimeError(f"MVP run job {run_id} claim belongs to {owner}, not {worker_id}")
    if run.status != "running":
        raise RuntimeError(f"MVP run job {run_id} is {run.status}, not running")
    return renew_mvp_run_claim(db, run, lease_seconds=lease_seconds)


def clear_mvp_run_claim(db: Session, run: MvpRunJob) -> MvpRunJob:
    run.claimed_by = None
    run.claimed_at = None
    run.heartbeat_at = None
    run.claim_expires_at = None
    db.commit()
    db.refresh(run)
    return run


def mark_mvp_run_running(db: Session, run: MvpRunJob) -> MvpRunJob:
    run.status = "running"
    run.started_at = run.started_at or datetime.utcnow()
    run.finished_at = None
    run.error = None
    db.commit()
    db.refresh(run)
    create_mvp_run_event(db, run, event_type="started", message="MVP run job started.", worker_id=run.claimed_by)
    return run


def request_mvp_run_cancel(db: Session, run: MvpRunJob, *, requested_by: str = "api", reason: Optional[str] = None) -> MvpRunJob:
    run.cancel_requested = True
    run.cancel_requested_at = datetime.utcnow()
    run.cancel_requested_by = requested_by
    run.cancel_reason = reason
    db.commit()
    db.refresh(run)
    create_mvp_run_event(
        db,
        run,
        event_type="cancel_requested",
        message="MVP run job cancellation requested.",
        worker_id=requested_by,
        metadata={"reason": reason} if reason else {},
    )
    return run


def clear_mvp_run_cancel_request(db: Session, run: MvpRunJob) -> MvpRunJob:
    run.cancel_requested = False
    run.cancel_requested_at = None
    run.cancel_requested_by = None
    run.cancel_reason = None
    db.commit()
    db.refresh(run)
    return run


def save_mvp_run_progress(
    db: Session,
    run: MvpRunJob,
    *,
    snapshot_json: str,
    current_chunk_index: int,
    processed_chunks_count: int,
) -> MvpRunJob:
    run.progress_json = snapshot_json
    run.last_progress_at = datetime.utcnow()
    run.current_chunk_index = max(0, int(current_chunk_index))
    run.processed_chunks_count = max(0, int(processed_chunks_count))
    db.commit()
    db.refresh(run)
    create_mvp_run_event(
        db,
        run,
        event_type="progress",
        message="MVP run job progress updated.",
        worker_id=run.claimed_by,
        metadata={"current_chunk_index": run.current_chunk_index, "processed_chunks_count": run.processed_chunks_count},
    )
    return run


def clear_mvp_run_progress(db: Session, run: MvpRunJob) -> MvpRunJob:
    run.progress_json = None
    run.last_progress_at = None
    run.current_chunk_index = 0
    run.processed_chunks_count = 0
    db.commit()
    db.refresh(run)
    return run


def mark_mvp_run_done(db: Session, run: MvpRunJob, result_json: str, *, processed: int, done_delta: int, failed_delta: int, stopped_reason: str) -> MvpRunJob:
    run.status = "done"
    run.result_json = result_json
    run.total_processed_count = processed
    run.total_done_delta = done_delta
    run.total_failed_delta = failed_delta
    run.stopped_reason = stopped_reason
    run.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(run)
    create_mvp_run_event(
        db,
        run,
        event_type="done",
        message="MVP run job completed.",
        metadata={"processed": processed, "done_delta": done_delta, "failed_delta": failed_delta, "stopped_reason": stopped_reason},
    )
    return run


def mark_mvp_run_failed(db: Session, run: MvpRunJob, error: str) -> MvpRunJob:
    run.status = "failed"
    run.error = error
    run.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(run)
    create_mvp_run_event(db, run, event_type="failed", message=error, worker_id=run.claimed_by)
    return run


def mark_mvp_run_cancelled(
    db: Session,
    run: MvpRunJob,
    *,
    result_json: Optional[str] = None,
    processed: Optional[int] = None,
    done_delta: Optional[int] = None,
    failed_delta: Optional[int] = None,
    stopped_reason: str = "cancelled",
) -> MvpRunJob:
    run.status = "cancelled"
    if result_json is not None:
        run.result_json = result_json
    if processed is not None:
        run.total_processed_count = processed
    if done_delta is not None:
        run.total_done_delta = done_delta
    if failed_delta is not None:
        run.total_failed_delta = failed_delta
    run.stopped_reason = stopped_reason
    run.claimed_by = None
    run.claimed_at = None
    run.heartbeat_at = None
    run.claim_expires_at = None
    run.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(run)
    create_mvp_run_event(
        db,
        run,
        event_type="cancelled",
        message="MVP run job cancelled.",
        metadata={"processed": processed, "done_delta": done_delta, "failed_delta": failed_delta, "stopped_reason": stopped_reason},
    )
    return run


def upsert_mvp_worker_status(
    db: Session,
    *,
    worker_id: str,
    status: str = "running",
    metadata_json: str = "{}",
) -> MvpWorkerStatus:
    row = get_mvp_worker_status(db, worker_id)
    now = datetime.utcnow()
    if row is None:
        row = MvpWorkerStatus(
            worker_id=worker_id,
            status=status,
            metadata_json=metadata_json,
            started_at=now,
            last_heartbeat_at=now,
            updated_at=now,
        )
        db.add(row)
    else:
        row.status = status
        row.metadata_json = metadata_json
        row.last_heartbeat_at = now
        row.updated_at = now
        if row.started_at is None or status == "running":
            row.started_at = row.started_at or now
        if status in {"running", "idle"}:
            row.stopped_at = None
    db.commit()
    db.refresh(row)
    return row


def get_mvp_worker_status(db: Session, worker_id: str) -> Optional[MvpWorkerStatus]:
    return db.scalar(select(MvpWorkerStatus).where(MvpWorkerStatus.worker_id == worker_id))


def list_mvp_worker_statuses(db: Session, limit: int = 20) -> List[MvpWorkerStatus]:
    return list(db.scalars(select(MvpWorkerStatus).order_by(MvpWorkerStatus.updated_at.desc()).limit(limit)).all())


def get_mvp_worker_alert_state(db: Session, alert_id: str) -> Optional[MvpWorkerAlertState]:
    return db.scalar(select(MvpWorkerAlertState).where(MvpWorkerAlertState.alert_id == alert_id))


def list_mvp_worker_alert_states(db: Session, alert_ids: List[str]) -> List[MvpWorkerAlertState]:
    if not alert_ids:
        return []
    return list(db.scalars(select(MvpWorkerAlertState).where(MvpWorkerAlertState.alert_id.in_(alert_ids))).all())


def _get_or_create_mvp_worker_alert_state(db: Session, alert_id: str) -> MvpWorkerAlertState:
    row = get_mvp_worker_alert_state(db, alert_id)
    if row is not None:
        return row
    now = datetime.utcnow()
    row = MvpWorkerAlertState(alert_id=alert_id, status="open", created_at=now, updated_at=now)
    db.add(row)
    db.flush()
    return row


def create_mvp_worker_alert_event(
    db: Session,
    *,
    alert_id: str,
    event_type: str,
    actor: str,
    previous_status: Optional[str],
    next_status: str,
    note: Optional[str] = None,
    snoozed_until: Optional[datetime] = None,
    metadata: Optional[dict] = None,
) -> MvpWorkerAlertEvent:
    row = MvpWorkerAlertEvent(
        alert_id=alert_id,
        event_type=event_type,
        actor=actor,
        note=note,
        previous_status=previous_status,
        next_status=next_status,
        snoozed_until=snoozed_until,
        metadata_json=json.dumps(metadata or {}, sort_keys=True),
    )
    db.add(row)
    db.flush()
    return row


def list_mvp_worker_alert_events(
    db: Session,
    *,
    limit: int = 50,
    alert_id: Optional[str] = None,
    event_type: Optional[str] = None,
    actor: Optional[str] = None,
) -> List[MvpWorkerAlertEvent]:
    statement = select(MvpWorkerAlertEvent)
    if alert_id:
        statement = statement.where(MvpWorkerAlertEvent.alert_id == alert_id)
    if event_type:
        statement = statement.where(MvpWorkerAlertEvent.event_type == event_type)
    if actor:
        statement = statement.where(MvpWorkerAlertEvent.actor == actor)
    statement = statement.order_by(MvpWorkerAlertEvent.created_at.desc(), MvpWorkerAlertEvent.id.desc()).limit(max(1, min(int(limit), 500)))
    return list(db.scalars(statement).all())


def acknowledge_mvp_worker_alert(db: Session, alert_id: str, *, actor: str = "operator", note: Optional[str] = None) -> MvpWorkerAlertState:
    now = datetime.utcnow()
    row = _get_or_create_mvp_worker_alert_state(db, alert_id)
    previous_status = row.status
    row.status = "acknowledged"
    row.acknowledged_at = now
    row.acknowledged_by = actor
    row.snoozed_until = None
    row.note = note
    row.updated_at = now
    create_mvp_worker_alert_event(
        db,
        alert_id=alert_id,
        event_type="acknowledged",
        actor=actor,
        previous_status=previous_status,
        next_status=row.status,
        note=note,
    )
    db.commit()
    db.refresh(row)
    return row


def snooze_mvp_worker_alert(db: Session, alert_id: str, *, actor: str = "operator", minutes: int = 15, note: Optional[str] = None) -> MvpWorkerAlertState:
    now = datetime.utcnow()
    row = _get_or_create_mvp_worker_alert_state(db, alert_id)
    previous_status = row.status
    snoozed_until = now + timedelta(minutes=max(1, min(int(minutes), 1440)))
    row.status = "snoozed"
    row.acknowledged_at = now
    row.acknowledged_by = actor
    row.snoozed_until = snoozed_until
    row.note = note
    row.updated_at = now
    create_mvp_worker_alert_event(
        db,
        alert_id=alert_id,
        event_type="snoozed",
        actor=actor,
        previous_status=previous_status,
        next_status=row.status,
        note=note,
        snoozed_until=snoozed_until,
        metadata={"minutes": max(1, min(int(minutes), 1440))},
    )
    db.commit()
    db.refresh(row)
    return row


def unsnooze_mvp_worker_alert(db: Session, alert_id: str, *, actor: str = "operator", note: Optional[str] = None) -> MvpWorkerAlertState:
    now = datetime.utcnow()
    row = _get_or_create_mvp_worker_alert_state(db, alert_id)
    previous_status = row.status
    row.status = "open"
    row.snoozed_until = None
    row.acknowledged_by = actor
    row.note = note if note is not None else row.note
    row.updated_at = now
    create_mvp_worker_alert_event(
        db,
        alert_id=alert_id,
        event_type="unsnoozed",
        actor=actor,
        previous_status=previous_status,
        next_status=row.status,
        note=note,
    )
    db.commit()
    db.refresh(row)
    return row


def resolve_mvp_worker_alert(db: Session, alert_id: str, *, actor: str = "operator", note: Optional[str] = None) -> MvpWorkerAlertState:
    now = datetime.utcnow()
    row = _get_or_create_mvp_worker_alert_state(db, alert_id)
    previous_status = row.status
    row.status = "resolved"
    row.acknowledged_at = row.acknowledged_at or now
    row.acknowledged_by = actor
    row.snoozed_until = None
    row.note = note
    row.updated_at = now
    create_mvp_worker_alert_event(
        db,
        alert_id=alert_id,
        event_type="resolved",
        actor=actor,
        previous_status=previous_status,
        next_status=row.status,
        note=note,
    )
    db.commit()
    db.refresh(row)
    return row


def assign_mvp_worker_alert(db: Session, alert_id: str, *, actor: str = "operator", assigned_to: str, note: Optional[str] = None) -> MvpWorkerAlertState:
    now = datetime.utcnow()
    row = _get_or_create_mvp_worker_alert_state(db, alert_id)
    previous_assignee = row.assigned_to
    previous_status = row.status
    row.assigned_to = assigned_to
    row.assigned_at = now
    row.assigned_by = actor
    row.note = note if note is not None else row.note
    row.updated_at = now
    create_mvp_worker_alert_event(
        db,
        alert_id=alert_id,
        event_type="assigned",
        actor=actor,
        previous_status=previous_status,
        next_status=row.status,
        note=note,
        metadata={"previous_assignee": previous_assignee, "next_assignee": assigned_to},
    )
    db.commit()
    db.refresh(row)
    return row


def unassign_mvp_worker_alert(db: Session, alert_id: str, *, actor: str = "operator", note: Optional[str] = None) -> MvpWorkerAlertState:
    now = datetime.utcnow()
    row = _get_or_create_mvp_worker_alert_state(db, alert_id)
    previous_assignee = row.assigned_to
    previous_status = row.status
    row.assigned_to = None
    row.assigned_at = None
    row.assigned_by = None
    row.note = note if note is not None else row.note
    row.updated_at = now
    create_mvp_worker_alert_event(
        db,
        alert_id=alert_id,
        event_type="unassigned",
        actor=actor,
        previous_status=previous_status,
        next_status=row.status,
        note=note,
        metadata={"previous_assignee": previous_assignee, "next_assignee": None},
    )
    db.commit()
    db.refresh(row)
    return row


def get_mvp_alert_notification_by_dedupe_key(db: Session, dedupe_key: str) -> Optional[MvpAlertNotification]:
    return db.scalar(select(MvpAlertNotification).where(MvpAlertNotification.dedupe_key == dedupe_key))


def create_mvp_alert_notification(
    db: Session,
    *,
    alert_id: str,
    notification_type: str,
    severity: str,
    recipient: str,
    channel: str,
    dedupe_key: str,
    message: str,
    metadata: Optional[dict] = None,
) -> Optional[MvpAlertNotification]:
    existing = get_mvp_alert_notification_by_dedupe_key(db, dedupe_key)
    if existing is not None:
        return None
    row = MvpAlertNotification(
        alert_id=alert_id,
        notification_type=notification_type,
        severity=severity,
        recipient=recipient,
        channel=channel,
        status="queued",
        dedupe_key=dedupe_key,
        message=message,
        metadata_json=json.dumps(metadata or {}, sort_keys=True),
        attempt_count=0,
        max_attempts=3,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_mvp_alert_notifications(
    db: Session,
    *,
    limit: int = 50,
    status: Optional[str] = None,
    recipient: Optional[str] = None,
    channel: Optional[str] = None,
) -> List[MvpAlertNotification]:
    statement = select(MvpAlertNotification)
    if status:
        statement = statement.where(MvpAlertNotification.status == status)
    if recipient:
        statement = statement.where(MvpAlertNotification.recipient == recipient)
    if channel:
        statement = statement.where(MvpAlertNotification.channel == channel)
    statement = statement.order_by(MvpAlertNotification.created_at.desc(), MvpAlertNotification.id.desc()).limit(max(1, min(int(limit), 500)))
    return list(db.scalars(statement).all())


def get_mvp_alert_notification(db: Session, notification_id: int) -> Optional[MvpAlertNotification]:
    return db.get(MvpAlertNotification, notification_id)


def mark_mvp_alert_notification_sent(db: Session, notification: MvpAlertNotification) -> MvpAlertNotification:
    notification.status = "sent"
    notification.sent_at = datetime.utcnow()
    notification.failed_at = None
    notification.error = None
    notification.next_retry_at = None
    db.commit()
    db.refresh(notification)
    return notification


def mark_mvp_alert_notification_failed(db: Session, notification: MvpAlertNotification, error: str) -> MvpAlertNotification:
    now = datetime.utcnow()
    attempt_count = (notification.attempt_count or 0) + 1
    notification.status = "failed"
    notification.failed_at = now
    notification.last_attempt_at = now
    notification.attempt_count = attempt_count
    notification.error = error
    config = get_or_create_mvp_notification_channel_config(db, notification.channel, notification.recipient)
    max_attempts = config.max_attempts or notification.max_attempts or 3
    notification.max_attempts = max_attempts
    if attempt_count < max_attempts:
        backoff_schedule = _parse_backoff_seconds(config.backoff_seconds_json)
        backoff_seconds = backoff_schedule[min(attempt_count - 1, len(backoff_schedule) - 1)] if backoff_schedule else (60 if attempt_count == 1 else 300)
        notification.next_retry_at = now + timedelta(seconds=backoff_seconds)
        notification.dead_letter_at = None
    else:
        notification.next_retry_at = None
        notification.dead_letter_at = now
    db.commit()
    db.refresh(notification)
    return notification


def mark_mvp_alert_notification_skipped(db: Session, notification: MvpAlertNotification) -> MvpAlertNotification:
    notification.status = "skipped"
    notification.sent_at = None
    notification.failed_at = None
    notification.error = None
    notification.next_retry_at = None
    db.commit()
    db.refresh(notification)
    return notification


def reset_mvp_alert_notification_for_retry(db: Session, notification: MvpAlertNotification) -> MvpAlertNotification:
    notification.status = "queued"
    notification.next_retry_at = None
    notification.dead_letter_at = None
    db.commit()
    db.refresh(notification)
    return notification


def list_retryable_mvp_alert_notifications(db: Session, *, now: Optional[datetime] = None, limit: int = 50, channel: Optional[str] = None) -> List[MvpAlertNotification]:
    now = now or datetime.utcnow()
    statement = (
        select(MvpAlertNotification)
        .where(MvpAlertNotification.status == "failed")
        .where(MvpAlertNotification.dead_letter_at.is_(None))
        .where(MvpAlertNotification.next_retry_at.is_not(None))
        .where(MvpAlertNotification.next_retry_at <= now)
        .where(MvpAlertNotification.attempt_count < MvpAlertNotification.max_attempts)
        .order_by(MvpAlertNotification.next_retry_at.asc(), MvpAlertNotification.id.asc())
        .limit(max(1, min(int(limit), 500)))
    )
    if channel:
        statement = statement.where(MvpAlertNotification.channel == channel)
    return list(db.scalars(statement).all())


def get_or_create_mvp_notification_scheduler_state(
    db: Session,
    scheduler_id: str = "dashboard-scheduler",
    *,
    interval_seconds: int = 30,
    metadata: Optional[dict] = None,
) -> MvpNotificationSchedulerState:
    row = db.scalar(select(MvpNotificationSchedulerState).where(MvpNotificationSchedulerState.scheduler_id == scheduler_id))
    now = datetime.utcnow()
    if row is None:
        row = MvpNotificationSchedulerState(
            scheduler_id=scheduler_id,
            status="idle",
            interval_seconds=max(1, int(interval_seconds)),
            metadata_json=json.dumps(metadata or {}, sort_keys=True),
            created_at=now,
            updated_at=now,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def mark_mvp_notification_scheduler_running(db: Session, state: MvpNotificationSchedulerState, *, interval_seconds: int = 30, metadata: Optional[dict] = None) -> MvpNotificationSchedulerState:
    now = datetime.utcnow()
    state.status = "running"
    state.last_started_at = now
    state.last_heartbeat_at = now
    state.interval_seconds = max(1, int(interval_seconds))
    if metadata is not None:
        state.metadata_json = json.dumps(metadata, sort_keys=True)
    state.last_error = None
    state.updated_at = now
    db.commit()
    db.refresh(state)
    return state


def mark_mvp_notification_scheduler_finished(db: Session, state: MvpNotificationSchedulerState, *, created_count: int, skipped_count: int) -> MvpNotificationSchedulerState:
    now = datetime.utcnow()
    state.status = "idle"
    state.last_finished_at = now
    state.last_heartbeat_at = now
    state.last_created_count = max(0, int(created_count))
    state.last_skipped_count = max(0, int(skipped_count))
    state.last_error = None
    state.updated_at = now
    db.commit()
    db.refresh(state)
    return state


def mark_mvp_notification_scheduler_failed(db: Session, state: MvpNotificationSchedulerState, error: str) -> MvpNotificationSchedulerState:
    now = datetime.utcnow()
    state.status = "failed"
    state.last_finished_at = now
    state.last_heartbeat_at = now
    state.last_error = error
    state.updated_at = now
    db.commit()
    db.refresh(state)
    return state


def mark_mvp_notification_scheduler_stopped(db: Session, state: MvpNotificationSchedulerState) -> MvpNotificationSchedulerState:
    now = datetime.utcnow()
    state.status = "stopped"
    state.last_heartbeat_at = now
    state.updated_at = now
    db.commit()
    db.refresh(state)
    return state


def _parse_backoff_seconds(raw: str) -> List[int]:
    try:
        value = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return [60, 300]
    if not isinstance(value, list):
        return [60, 300]
    parsed = [max(1, int(item)) for item in value if isinstance(item, (int, float, str)) and str(item).isdigit()]
    return parsed or [60, 300]


def get_or_create_mvp_notification_channel_config(
    db: Session,
    channel: str = "dashboard",
    recipient: str = "dashboard",
) -> MvpNotificationChannelConfig:
    row = db.scalar(
        select(MvpNotificationChannelConfig)
        .where(MvpNotificationChannelConfig.channel == channel)
        .where(MvpNotificationChannelConfig.recipient == recipient)
    )
    now = datetime.utcnow()
    if row is None:
        is_telegram = channel == "telegram"
        row = MvpNotificationChannelConfig(
            channel=channel,
            recipient=recipient,
            enabled=False if is_telegram else True,
            min_severity="critical" if is_telegram else "info",
            max_per_run=5 if is_telegram else 20,
            max_attempts=3,
            backoff_seconds_json=json.dumps([60, 300]),
            dry_run=True if is_telegram else False,
            metadata_json="{}",
            created_at=now,
            updated_at=now,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def list_mvp_notification_channel_configs(db: Session, limit: int = 100) -> List[MvpNotificationChannelConfig]:
    return list(
        db.scalars(
            select(MvpNotificationChannelConfig)
            .order_by(MvpNotificationChannelConfig.channel.asc(), MvpNotificationChannelConfig.recipient.asc())
            .limit(max(1, min(int(limit), 500)))
        ).all()
    )


def update_mvp_notification_channel_config(
    db: Session,
    config: MvpNotificationChannelConfig,
    *,
    enabled: Optional[bool] = None,
    min_severity: Optional[str] = None,
    max_per_run: Optional[int] = None,
    max_attempts: Optional[int] = None,
    backoff_seconds: Optional[List[int]] = None,
    dry_run: Optional[bool] = None,
    metadata: Optional[dict] = None,
) -> MvpNotificationChannelConfig:
    if enabled is not None:
        config.enabled = bool(enabled)
    if min_severity is not None:
        config.min_severity = min_severity if min_severity in {"info", "warning", "critical"} else "info"
    if max_per_run is not None:
        config.max_per_run = max(1, min(int(max_per_run), 500))
    if max_attempts is not None:
        config.max_attempts = max(1, min(int(max_attempts), 20))
    if backoff_seconds is not None:
        config.backoff_seconds_json = json.dumps([max(1, int(item)) for item in backoff_seconds], sort_keys=True)
    if dry_run is not None:
        config.dry_run = bool(dry_run)
    if metadata is not None:
        config.metadata_json = json.dumps(metadata, sort_keys=True)
    config.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(config)
    return config


def get_mvp_telegram_message_ref(db: Session, ref_id: int) -> Optional[MvpTelegramMessageRef]:
    return db.get(MvpTelegramMessageRef, ref_id)


def create_or_update_mvp_telegram_message_ref(
    db: Session,
    *,
    alert_id: str,
    chat_id: str,
    message_id: str,
    notification_id: Optional[int] = None,
    channel: str = "telegram",
    recipient: str = "telegram",
    status: str = "active",
    metadata: Optional[dict] = None,
) -> MvpTelegramMessageRef:
    safe_chat_id = str(chat_id)
    safe_message_id = str(message_id)
    statement = (
        select(MvpTelegramMessageRef)
        .where(MvpTelegramMessageRef.chat_id == safe_chat_id)
        .where(MvpTelegramMessageRef.message_id == safe_message_id)
    )
    row = db.scalar(statement)
    if row is None and notification_id is not None:
        row = db.scalar(
            select(MvpTelegramMessageRef)
            .where(MvpTelegramMessageRef.alert_id == alert_id)
            .where(MvpTelegramMessageRef.notification_id == notification_id)
        )
    now = datetime.utcnow()
    if row is None:
        row = MvpTelegramMessageRef(
            alert_id=alert_id,
            notification_id=notification_id,
            chat_id=safe_chat_id,
            message_id=safe_message_id,
            channel=channel,
            recipient=recipient,
            status=status,
            metadata_json=json.dumps(metadata or {}, sort_keys=True),
            created_at=now,
            updated_at=now,
        )
        db.add(row)
    else:
        row.alert_id = alert_id
        row.notification_id = notification_id if notification_id is not None else row.notification_id
        row.chat_id = safe_chat_id
        row.message_id = safe_message_id
        row.channel = channel
        row.recipient = recipient
        row.status = status
        if metadata is not None:
            row.metadata_json = json.dumps(metadata, sort_keys=True)
        row.updated_at = now
    db.commit()
    db.refresh(row)
    return row


def list_mvp_telegram_message_refs(
    db: Session,
    *,
    alert_id: Optional[str] = None,
    limit: int = 50,
) -> List[MvpTelegramMessageRef]:
    statement = select(MvpTelegramMessageRef)
    if alert_id:
        statement = statement.where(MvpTelegramMessageRef.alert_id == alert_id)
    statement = statement.order_by(MvpTelegramMessageRef.updated_at.desc(), MvpTelegramMessageRef.id.desc()).limit(max(1, min(int(limit), 500)))
    return list(db.scalars(statement).all())


def mark_mvp_telegram_message_ref_updated(db: Session, ref: MvpTelegramMessageRef) -> MvpTelegramMessageRef:
    now = datetime.utcnow()
    ref.status = "updated"
    ref.last_update_at = now
    ref.last_update_error = None
    ref.updated_at = now
    db.commit()
    db.refresh(ref)
    return ref


def mark_mvp_telegram_message_ref_update_failed(db: Session, ref: MvpTelegramMessageRef, error: str) -> MvpTelegramMessageRef:
    ref.status = "update_failed"
    ref.last_update_error = error
    ref.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ref)
    return ref


def mark_mvp_worker_heartbeat(
    db: Session,
    worker: MvpWorkerStatus,
    *,
    status: Optional[str] = None,
    last_run_job_id: Optional[int] = None,
    processed_delta: int = 0,
    failed_delta: int = 0,
    last_error: Optional[str] = None,
    metadata_json: Optional[str] = None,
) -> MvpWorkerStatus:
    now = datetime.utcnow()
    worker.last_heartbeat_at = now
    worker.updated_at = now
    if status is not None:
        worker.status = status
    if last_run_job_id is not None:
        worker.last_run_job_id = last_run_job_id
    worker.processed_jobs_count = (worker.processed_jobs_count or 0) + processed_delta
    worker.failed_jobs_count = (worker.failed_jobs_count or 0) + failed_delta
    if last_error is not None:
        worker.last_error = last_error
    if metadata_json is not None:
        worker.metadata_json = metadata_json
    db.commit()
    db.refresh(worker)
    return worker


def mark_mvp_worker_stopped(db: Session, worker: MvpWorkerStatus) -> MvpWorkerStatus:
    now = datetime.utcnow()
    worker.status = "stopped"
    worker.stopped_at = now
    worker.updated_at = now
    worker.last_heartbeat_at = now
    db.commit()
    db.refresh(worker)
    return worker


def mark_mvp_worker_failed(db: Session, worker: MvpWorkerStatus, error: str) -> MvpWorkerStatus:
    now = datetime.utcnow()
    worker.status = "failed"
    worker.last_error = error
    worker.stopped_at = now
    worker.updated_at = now
    worker.last_heartbeat_at = now
    db.commit()
    db.refresh(worker)
    return worker


def mark_batch_item_done(db: Session, item: BatchSolveItem) -> BatchSolveItem:
    item.status = "done"
    item.worker_id = None
    item.heartbeat_at = datetime.utcnow()
    item.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    refresh_batch_counts(db, item.batch_id)
    return item


def mark_batch_item_failed(db: Session, item: BatchSolveItem, error: str) -> BatchSolveItem:
    item.status = "failed"
    item.error = error
    item.worker_id = None
    item.heartbeat_at = datetime.utcnow()
    item.finished_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    refresh_batch_counts(db, item.batch_id)
    return item


def save_current_solution_to_library(
    db: Session,
    situation: PokerSituation,
    settings: SolverSettings,
    analysis: DecisionAnalysis,
    solver_kind: str = "texas_solver",
    solver_version: str = None,
    config_name: str = "manual",
) -> tuple[SpotDefinition, SolverConfigVersion, SolutionRecord]:
    spot = create_or_get_spot_definition(db, situation)
    config = create_or_get_solver_config_version(db, settings, config_name, solver_kind, solver_version)
    solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, analysis)
    return spot, config, solution


def create_study_mark(db: Session, payload: StudyMarkCreate) -> StudyMark:
    if get_spot_definition(db, payload.spot_id) is None:
        raise ValueError(f"Spot not found: {payload.spot_id}")
    if get_solver_config_version(db, payload.config_id) is None:
        raise ValueError(f"Solver config not found: {payload.config_id}")
    row = StudyMark(
        spot_id=payload.spot_id,
        config_id=payload.config_id,
        mark_type=payload.mark_type,
        note=payload.note,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_study_marks(db: Session, mark_type: str = None, spot_id: str = None, config_id: str = None) -> List[StudyMark]:
    statement = select(StudyMark)
    if mark_type:
        statement = statement.where(StudyMark.mark_type == mark_type)
    if spot_id:
        statement = statement.where(StudyMark.spot_id == spot_id)
    if config_id:
        statement = statement.where(StudyMark.config_id == config_id)
    return list(db.scalars(statement.order_by(StudyMark.updated_at.desc())).all())


def list_review_queue_marks(db: Session, mark_types: List[str], status: str = None) -> List[StudyMark]:
    statement = select(StudyMark)
    if mark_types:
        statement = statement.where(StudyMark.mark_type.in_(mark_types))
    if status:
        statement = statement.where(StudyMark.status == status)
    return list(db.scalars(statement).all())


def get_study_mark(db: Session, mark_id: int) -> Optional[StudyMark]:
    return db.get(StudyMark, mark_id)


def delete_study_mark(db: Session, mark: StudyMark) -> None:
    db.delete(mark)
    db.commit()


def apply_review_action(db: Session, mark: StudyMark, action: str) -> StudyMark:
    now = datetime.utcnow()
    if action == "done":
        mark.status = "done"
        mark.last_reviewed_at = now
        mark.review_count = (mark.review_count or 0) + 1
        mark.next_review_at = None
    elif action == "again":
        mark.status = "open"
        mark.last_reviewed_at = now
        mark.review_count = (mark.review_count or 0) + 1
        mark.next_review_at = now
    elif action == "later":
        mark.status = "snoozed"
        mark.last_reviewed_at = now
        mark.review_count = (mark.review_count or 0) + 1
        mark.next_review_at = now + timedelta(days=1)
    elif action == "archive":
        mark.status = "archived"
    else:
        raise ValueError(f"Unsupported review action: {action}")
    db.add(StudyReviewEvent(mark_id=mark.id, spot_id=mark.spot_id, config_id=mark.config_id, action=action, created_at=now))
    mark.updated_at = now
    db.commit()
    db.refresh(mark)
    return mark


def list_study_review_events(db: Session, mark_ids: List[int] = None, date_from=None, date_to=None) -> List[StudyReviewEvent]:
    if mark_ids is not None and len(mark_ids) == 0:
        return []
    statement = select(StudyReviewEvent)
    if mark_ids:
        statement = statement.where(StudyReviewEvent.mark_id.in_(mark_ids))
    if date_from:
        statement = statement.where(StudyReviewEvent.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        statement = statement.where(StudyReviewEvent.created_at <= datetime.combine(date_to, datetime.max.time()))
    return list(db.scalars(statement.order_by(StudyReviewEvent.created_at.desc())).all())


def create_drill_session(db: Session, session_id: str, settings_json: str, recommendations: List[object]) -> DrillSession:
    session = DrillSession(
        session_id=session_id,
        status="completed" if len(recommendations) == 0 else "active",
        source="recommendations",
        total_count=len(recommendations),
        current_index=0,
        settings_json=settings_json,
        completed_at=datetime.utcnow() if len(recommendations) == 0 else None,
    )
    db.add(session)
    db.flush()
    for index, recommendation in enumerate(recommendations):
        db.add(
            DrillSessionItem(
                session_id=session_id,
                mark_id=recommendation.mark_id,
                spot_id=recommendation.spot_id,
                config_id=recommendation.config_id,
                order_index=index,
                status="pending",
            )
        )
    db.commit()
    db.refresh(session)
    return session


def get_drill_session(db: Session, session_id: str) -> Optional[DrillSession]:
    return db.scalar(select(DrillSession).where(DrillSession.session_id == session_id))


def list_drill_session_items(db: Session, session_id: str) -> List[DrillSessionItem]:
    statement = select(DrillSessionItem).where(DrillSessionItem.session_id == session_id).order_by(DrillSessionItem.order_index)
    return list(db.scalars(statement).all())


def get_drill_session_item(db: Session, session_id: str, item_id: int) -> Optional[DrillSessionItem]:
    return db.scalar(select(DrillSessionItem).where(DrillSessionItem.session_id == session_id, DrillSessionItem.id == item_id))


def save_drill_item_answer(
    db: Session,
    session: DrillSession,
    item: DrillSessionItem,
    selected_action: str,
    selected_amount: Optional[float],
    is_correct: Optional[bool],
    score_delta: Optional[float],
) -> DrillSessionItem:
    item.status = "answered"
    item.selected_action = selected_action
    item.selected_amount = selected_amount
    item.is_correct = None if is_correct is None else int(is_correct)
    item.score_delta = score_delta
    item.answered_at = datetime.utcnow()
    _refresh_drill_session_progress(db, session)
    db.commit()
    db.refresh(item)
    return item


def skip_drill_session_item(db: Session, session: DrillSession, item: DrillSessionItem) -> DrillSessionItem:
    item.status = "skipped"
    item.answered_at = datetime.utcnow()
    _refresh_drill_session_progress(db, session)
    db.commit()
    db.refresh(item)
    return item


def _refresh_drill_session_progress(db: Session, session: DrillSession) -> None:
    items = list_drill_session_items(db, session.session_id)
    next_pending = next((item.order_index for item in items if item.status == "pending"), None)
    session.current_index = next_pending if next_pending is not None else session.total_count
    if items and all(item.status in {"answered", "skipped"} for item in items):
        session.status = "completed"
        session.completed_at = datetime.utcnow()
    elif session.total_count == 0:
        session.status = "completed"
        session.completed_at = datetime.utcnow()
    db.add(session)


def create_knowledge_base_build(
    db: Session,
    build_id: str,
    scope_id: str,
    name: str,
    config_id: str,
    pack_id: str,
    batch_id: int,
    planned_count: int,
    coverage_json: str,
) -> KnowledgeBaseBuild:
    row = KnowledgeBaseBuild(
        build_id=build_id,
        scope_id=scope_id,
        name=name,
        status="batch_created",
        pack_id=pack_id,
        batch_id=batch_id,
        config_id=config_id,
        planned_count=planned_count,
        coverage_json=coverage_json,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_knowledge_base_build(db: Session, build_id: str) -> Optional[KnowledgeBaseBuild]:
    return db.scalar(select(KnowledgeBaseBuild).where(KnowledgeBaseBuild.build_id == build_id))


def list_knowledge_base_builds(db: Session) -> List[KnowledgeBaseBuild]:
    return list(db.scalars(select(KnowledgeBaseBuild).order_by(KnowledgeBaseBuild.created_at.desc())).all())


def update_knowledge_base_build(
    db: Session,
    build: KnowledgeBaseBuild,
    status: str = None,
    solved_count: int = None,
    failed_count: int = None,
    coverage_json: str = None,
    is_archived: int = None,
    archived_at: datetime = None,
    is_primary: int = None,
    primary_at: datetime = None,
    activated_from_build_id: str = None,
) -> KnowledgeBaseBuild:
    if status is not None:
        build.status = status
    if solved_count is not None:
        build.solved_count = solved_count
    if failed_count is not None:
        build.failed_count = failed_count
    if coverage_json is not None:
        build.coverage_json = coverage_json
    if is_archived is not None:
        build.is_archived = is_archived
    if archived_at is not None or is_archived == 0:
        build.archived_at = archived_at
    if is_primary is not None:
        build.is_primary = is_primary
    if primary_at is not None or is_primary == 0:
        build.primary_at = primary_at
    if activated_from_build_id is not None or is_primary == 0:
        build.activated_from_build_id = activated_from_build_id
    build.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(build)
    return build


def create_branch_candidate(
    db: Session,
    candidate_id: str,
    source_spot_id: Optional[str],
    position_family: str,
    street: str,
    stack_depth: str,
    action_line: str,
    recommended_scope_name: str,
    reason: Optional[str] = None,
    priority: int = 50,
    status: str = "planned",
) -> KnowledgeBaseBranchCandidate:
    row = KnowledgeBaseBranchCandidate(
        candidate_id=candidate_id,
        source_spot_id=source_spot_id,
        position_family=position_family,
        street=street,
        stack_depth=stack_depth,
        action_line=action_line,
        recommended_scope_name=recommended_scope_name,
        reason=reason,
        priority=priority,
        status=status,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_branch_candidate(db: Session, candidate_id: str) -> Optional[KnowledgeBaseBranchCandidate]:
    return db.scalar(select(KnowledgeBaseBranchCandidate).where(KnowledgeBaseBranchCandidate.candidate_id == candidate_id))


def list_branch_candidates(db: Session) -> List[KnowledgeBaseBranchCandidate]:
    return list(
        db.scalars(
            select(KnowledgeBaseBranchCandidate).order_by(
                KnowledgeBaseBranchCandidate.priority.desc(),
                KnowledgeBaseBranchCandidate.created_at.desc(),
            )
        ).all()
    )


def find_existing_branch_candidate(
    db: Session,
    position_family: str,
    street: str,
    stack_depth: str,
    action_line: str,
) -> Optional[KnowledgeBaseBranchCandidate]:
    return db.scalar(
        select(KnowledgeBaseBranchCandidate)
        .where(KnowledgeBaseBranchCandidate.position_family == position_family)
        .where(KnowledgeBaseBranchCandidate.street == street)
        .where(KnowledgeBaseBranchCandidate.stack_depth == stack_depth)
        .where(KnowledgeBaseBranchCandidate.action_line == action_line)
        .where(KnowledgeBaseBranchCandidate.status != "rejected")
        .order_by(KnowledgeBaseBranchCandidate.created_at.desc())
    )


def update_branch_candidate(
    db: Session,
    candidate: KnowledgeBaseBranchCandidate,
    status: Optional[str] = None,
    reason: Optional[str] = None,
    priority: Optional[int] = None,
    promoted_build_id: Optional[str] = None,
) -> KnowledgeBaseBranchCandidate:
    if status is not None:
        candidate.status = status
    if reason is not None:
        candidate.reason = reason
    if priority is not None:
        candidate.priority = priority
    if promoted_build_id is not None:
        candidate.promoted_build_id = promoted_build_id
    candidate.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(candidate)
    return candidate


def save_branch_candidate_promotion_plan(
    db: Session,
    candidate: KnowledgeBaseBranchCandidate,
    preset_id: Optional[str],
    overrides: dict,
    notes: Optional[str] = None,
) -> KnowledgeBaseBranchCandidate:
    candidate.promotion_preset_id = preset_id
    candidate.promotion_overrides_json = json.dumps(overrides or {}, sort_keys=True, separators=(",", ":"))
    candidate.promotion_notes = notes
    candidate.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(candidate)
    return candidate


def create_candidate_audit_approval(
    db: Session,
    token: str,
    config_id: str,
    intended_action: str,
    include_promoted: bool,
    include_rejected: bool,
    limit: int,
    status: str,
    can_run_bulk: bool,
    queue_fingerprint: str,
    candidate_ids: List[str],
    check_statuses: dict,
    queue_snapshot: dict,
    expires_at: datetime,
) -> KnowledgeBaseCandidateAuditApproval:
    row = KnowledgeBaseCandidateAuditApproval(
        token=token,
        config_id=config_id,
        intended_action=intended_action,
        include_promoted=1 if include_promoted else 0,
        include_rejected=1 if include_rejected else 0,
        limit=limit,
        status=status,
        can_run_bulk=1 if can_run_bulk else 0,
        queue_fingerprint=queue_fingerprint,
        candidate_ids_json=json.dumps(candidate_ids, sort_keys=True, separators=(",", ":")),
        check_statuses_json=json.dumps(check_statuses, sort_keys=True, separators=(",", ":")),
        queue_snapshot_json=json.dumps(queue_snapshot or {}, sort_keys=True, separators=(",", ":")),
        expires_at=expires_at,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_candidate_audit_approval_by_token(db: Session, token: str) -> Optional[KnowledgeBaseCandidateAuditApproval]:
    return db.scalar(select(KnowledgeBaseCandidateAuditApproval).where(KnowledgeBaseCandidateAuditApproval.token == token))


def mark_candidate_audit_approval_used(db: Session, approval: KnowledgeBaseCandidateAuditApproval) -> KnowledgeBaseCandidateAuditApproval:
    approval.used_at = datetime.utcnow()
    db.commit()
    db.refresh(approval)
    return approval


def list_candidate_audit_approvals(
    db: Session,
    limit: int = 50,
    status: str = None,
    intended_action: str = None,
    active_only: bool = False,
) -> List[KnowledgeBaseCandidateAuditApproval]:
    statement = select(KnowledgeBaseCandidateAuditApproval)
    if status:
        statement = statement.where(KnowledgeBaseCandidateAuditApproval.status == status)
    if intended_action:
        statement = statement.where(KnowledgeBaseCandidateAuditApproval.intended_action == intended_action)
    if active_only:
        statement = statement.where(KnowledgeBaseCandidateAuditApproval.used_at.is_(None))
        statement = statement.where(KnowledgeBaseCandidateAuditApproval.expires_at > datetime.utcnow())
        statement = statement.where(KnowledgeBaseCandidateAuditApproval.can_run_bulk == 1)
    statement = statement.order_by(KnowledgeBaseCandidateAuditApproval.created_at.desc()).limit(max(1, min(limit, 200)))
    return list(db.scalars(statement).all())


def create_knowledge_base_event(
    db: Session,
    event_type: str,
    build_id: str = None,
    related_build_id: str = None,
    status: str = "info",
    message: str = "",
    metadata_json: str = "{}",
) -> KnowledgeBaseEvent:
    row = KnowledgeBaseEvent(
        event_type=event_type,
        build_id=build_id,
        related_build_id=related_build_id,
        status=status,
        message=message,
        metadata_json=metadata_json,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_knowledge_base_events(db: Session, limit: int = 50) -> List[KnowledgeBaseEvent]:
    return list(db.scalars(select(KnowledgeBaseEvent).order_by(KnowledgeBaseEvent.created_at.desc()).limit(limit)).all())


def list_knowledge_base_events_for_audit_approval(
    db: Session,
    token: str,
    approval_id: int,
    limit: int = 50,
) -> List[KnowledgeBaseEvent]:
    token_pattern = f"%{token}%"
    approval_id_pattern = f"%{approval_id}%"
    statement = (
        select(KnowledgeBaseEvent)
        .where(
            (KnowledgeBaseEvent.metadata_json.like(token_pattern))
            | (KnowledgeBaseEvent.metadata_json.like(approval_id_pattern))
        )
        .order_by(KnowledgeBaseEvent.created_at.desc())
        .limit(max(1, min(limit, 200)))
    )
    return list(db.scalars(statement).all())


def list_manual_action_events(
    db: Session,
    limit: int = 50,
    actor: Optional[str] = None,
    action: Optional[str] = None,
    from_approval: Optional[str] = None,
    candidate_id: Optional[str] = None,
    build_id: Optional[str] = None,
) -> List[KnowledgeBaseEvent]:
    manual_event_types = [
        "candidate_manual_promote_confirmed",
        "candidate_manual_build_run_confirmed",
        "manual_build_run_confirmed",
    ]
    statement = select(KnowledgeBaseEvent).where(KnowledgeBaseEvent.event_type.in_(manual_event_types))
    if actor:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"actor":"{actor}"%'))
    if action:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"action":"{action}"%'))
    if from_approval:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"from_approval":"{from_approval}"%'))
    if candidate_id:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"candidate_id":"{candidate_id}"%'))
    if build_id:
        statement = statement.where(
            (KnowledgeBaseEvent.build_id == build_id)
            | (KnowledgeBaseEvent.related_build_id == build_id)
            | (KnowledgeBaseEvent.metadata_json.like(f'%"build_id":"{build_id}"%'))
        )
    statement = statement.order_by(KnowledgeBaseEvent.created_at.desc()).limit(max(1, min(limit, 200)))
    return list(db.scalars(statement).all())


def list_decision_advisor_events(
    db: Session,
    limit: int = 50,
    actor: Optional[str] = None,
    status: Optional[str] = None,
    source: Optional[str] = None,
) -> List[KnowledgeBaseEvent]:
    statement = select(KnowledgeBaseEvent).where(KnowledgeBaseEvent.event_type == "decision_advisor_requested")
    if actor:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"actor":"{actor}"%'))
    if status:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"status":"{status}"%'))
    if source:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"source":"{source}"%'))
    statement = statement.order_by(KnowledgeBaseEvent.created_at.desc()).limit(max(1, min(limit, 200)))
    return list(db.scalars(statement).all())


def list_decision_inbox_events(
    db: Session,
    limit: int = 50,
    source: Optional[str] = None,
    status: Optional[str] = None,
) -> List[KnowledgeBaseEvent]:
    statement = select(KnowledgeBaseEvent).where(KnowledgeBaseEvent.event_type == "decision_situation_inbox_received")
    if source:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"source":"{source}"%'))
    if status:
        statement = statement.where(KnowledgeBaseEvent.metadata_json.like(f'%"status":"{status}"%'))
    statement = statement.order_by(KnowledgeBaseEvent.created_at.desc()).limit(max(1, min(limit, 200)))
    return list(db.scalars(statement).all())
