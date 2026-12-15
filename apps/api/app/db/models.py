from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class AnalysisCache(Base):
    __tablename__ = "analysis_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cache_key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    normalized_key: Mapped[str] = mapped_column(Text)
    situation_json: Mapped[str] = mapped_column(Text)
    analysis_json: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(32), default="mock")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_used_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    hit_count: Mapped[int] = mapped_column(Integer, default=0)


class SolveJob(Base):
    __tablename__ = "solve_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cache_key: Mapped[str] = mapped_column(String(64), index=True)
    situation_json: Mapped[str] = mapped_column(Text)
    settings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    solver_name: Mapped[str] = mapped_column(String(128), default="mock_solver")
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class SpotDefinition(Base):
    __tablename__ = "spot_definitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    spot_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    game: Mapped[str] = mapped_column(String(32), default="NLHE")
    format: Mapped[str] = mapped_column(String(32), default="tournament")
    street: Mapped[str] = mapped_column(String(16), index=True)
    position_family: Mapped[str] = mapped_column(String(64), index=True)
    stack_depth_bb: Mapped[float] = mapped_column(Float)
    pot_type: Mapped[str] = mapped_column(String(64), default="unknown")
    board_cards_json: Mapped[str] = mapped_column(Text)
    action_line: Mapped[str] = mapped_column(Text)
    situation_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SolverConfigVersion(Base):
    __tablename__ = "solver_config_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    config_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), default="default")
    solver_kind: Mapped[str] = mapped_column(String(64), index=True)
    solver_version: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    settings_hash: Mapped[str] = mapped_column(String(64), index=True)
    settings_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SolutionRecord(Base):
    __tablename__ = "solution_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    solution_id: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    spot_id: Mapped[str] = mapped_column(String(160), index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    status: Mapped[str] = mapped_column(String(32), default="done", index=True)
    analysis_json: Mapped[str] = mapped_column(Text)
    quality_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, index=True)
    node_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ev_source: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    run_dir: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class AdviceFixtureAuditEvent(Base):
    __tablename__ = "advice_fixture_audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    action: Mapped[str] = mapped_column(String(32), index=True)
    case_id: Mapped[str] = mapped_column(String(160), index=True)
    seed_run_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    cleanup_tag: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    spot_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    config_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    solution_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)
    result_status: Mapped[str] = mapped_column(String(64), index=True)
    success: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cleanup_mode: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    overwrite_existing: Mapped[bool] = mapped_column(Boolean, default=False)
    debug_token_configured: Mapped[bool] = mapped_column(Boolean, default=False)
    request_ip: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class SpotPack(Base):
    __tablename__ = "spot_packs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pack_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    spot_family: Mapped[str] = mapped_column(String(64), index=True)
    street: Mapped[str] = mapped_column(String(16), index=True)
    position_family: Mapped[str] = mapped_column(String(64), index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    generation_params_json: Mapped[str] = mapped_column(Text)
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SpotPackItem(Base):
    __tablename__ = "spot_pack_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pack_id: Mapped[str] = mapped_column(String(160), index=True)
    spot_id: Mapped[str] = mapped_column(String(160), index=True)
    board_cards_json: Mapped[str] = mapped_column(Text)
    hero_cards_json: Mapped[str] = mapped_column(Text)
    tags_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class BatchSolveJob(Base):
    __tablename__ = "batch_solve_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    queued_count: Mapped[int] = mapped_column(Integer, default=0)
    running_count: Mapped[int] = mapped_column(Integer, default=0)
    done_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    skipped_count: Mapped[int] = mapped_column(Integer, default=0)
    cancelled_count: Mapped[int] = mapped_column(Integer, default=0)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0)
    items_per_minute: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_seconds_remaining: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_processed_spot_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class BatchSolveItem(Base):
    __tablename__ = "batch_solve_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[int] = mapped_column(Integer, index=True)
    spot_id: Mapped[str] = mapped_column(String(160), index=True)
    solution_id: Mapped[str] = mapped_column(String(200), index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    worker_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    locked_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    heartbeat_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class MvpRunJob(Base):
    __tablename__ = "mvp_run_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    max_chunks: Mapped[int] = mapped_column(Integer, default=3)
    max_items_per_chunk: Mapped[int] = mapped_column(Integer, default=3)
    retry_failed: Mapped[bool] = mapped_column(Boolean, default=False)
    stop_on_error: Mapped[bool] = mapped_column(Boolean, default=False)
    stop_when_queue_empty: Mapped[bool] = mapped_column(Boolean, default=True)
    total_processed_count: Mapped[int] = mapped_column(Integer, default=0)
    total_done_delta: Mapped[int] = mapped_column(Integer, default=0)
    total_failed_delta: Mapped[int] = mapped_column(Integer, default=0)
    stopped_reason: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    result_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    progress_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_progress_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    current_chunk_index: Mapped[int] = mapped_column(Integer, default=0)
    processed_chunks_count: Mapped[int] = mapped_column(Integer, default=0)
    claimed_by: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    claimed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    heartbeat_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    claim_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    cancel_requested_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    cancel_requested_by: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class MvpWorkerStatus(Base):
    __tablename__ = "mvp_worker_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    worker_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="idle", index=True)
    last_heartbeat_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_run_job_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    processed_jobs_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_jobs_count: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    stopped_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MvpRunEvent(Base):
    __tablename__ = "mvp_run_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_id: Mapped[int] = mapped_column(Integer, index=True)
    batch_id: Mapped[int] = mapped_column(Integer, index=True)
    worker_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    message: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class MvpWorkerAlertState(Base):
    __tablename__ = "mvp_worker_alert_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_id: Mapped[str] = mapped_column(String(220), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    acknowledged_by: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    assigned_to: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    assigned_by: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MvpWorkerAlertEvent(Base):
    __tablename__ = "mvp_worker_alert_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_id: Mapped[str] = mapped_column(String(220), index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(160), default="operator", index=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    previous_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    next_status: Mapped[str] = mapped_column(String(32), index=True)
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class MvpAlertNotification(Base):
    __tablename__ = "mvp_alert_notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_id: Mapped[str] = mapped_column(String(220), index=True)
    notification_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(32), index=True)
    recipient: Mapped[str] = mapped_column(String(160), index=True)
    channel: Mapped[str] = mapped_column(String(64), default="dashboard", index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    dedupe_key: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    message: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    dead_letter_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class MvpNotificationSchedulerState(Base):
    __tablename__ = "mvp_notification_scheduler_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scheduler_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="idle", index=True)
    last_started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_heartbeat_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_created_count: Mapped[int] = mapped_column(Integer, default=0)
    last_skipped_count: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    interval_seconds: Mapped[int] = mapped_column(Integer, default=30)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MvpNotificationChannelConfig(Base):
    __tablename__ = "mvp_notification_channel_configs"
    __table_args__ = (UniqueConstraint("channel", "recipient", name="uq_mvp_notification_channel_recipient"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    channel: Mapped[str] = mapped_column(String(64), index=True)
    recipient: Mapped[str] = mapped_column(String(160), index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    min_severity: Mapped[str] = mapped_column(String(32), default="info")
    max_per_run: Mapped[int] = mapped_column(Integer, default=20)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    backoff_seconds_json: Mapped[str] = mapped_column(Text, default="[60, 300]")
    dry_run: Mapped[bool] = mapped_column(Boolean, default=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class MvpTelegramMessageRef(Base):
    __tablename__ = "mvp_telegram_message_refs"
    __table_args__ = (
        UniqueConstraint("chat_id", "message_id", name="uq_mvp_telegram_message_chat_message"),
        UniqueConstraint("alert_id", "notification_id", name="uq_mvp_telegram_message_alert_notification"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_id: Mapped[str] = mapped_column(String(220), index=True)
    notification_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    chat_id: Mapped[str] = mapped_column(String(160), index=True)
    message_id: Mapped[str] = mapped_column(String(160), index=True)
    channel: Mapped[str] = mapped_column(String(64), default="telegram", index=True)
    recipient: Mapped[str] = mapped_column(String(160), default="telegram", index=True)
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_update_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    last_update_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class StudyMark(Base):
    __tablename__ = "study_marks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    spot_id: Mapped[str] = mapped_column(String(160), index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    mark_type: Mapped[str] = mapped_column(String(32), index=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)
    last_reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    next_review_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class StudyReviewEvent(Base):
    __tablename__ = "study_review_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mark_id: Mapped[int] = mapped_column(Integer, index=True)
    spot_id: Mapped[str] = mapped_column(String(160), index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    action: Mapped[str] = mapped_column(String(32), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DrillSession(Base):
    __tablename__ = "drill_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
    source: Mapped[str] = mapped_column(String(64), default="recommendations")
    total_count: Mapped[int] = mapped_column(Integer, default=0)
    current_index: Mapped[int] = mapped_column(Integer, default=0)
    settings_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class DrillSessionItem(Base):
    __tablename__ = "drill_session_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(String(160), index=True)
    mark_id: Mapped[int] = mapped_column(Integer, index=True)
    spot_id: Mapped[str] = mapped_column(String(160), index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    order_index: Mapped[int] = mapped_column(Integer, index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    selected_action: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    selected_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_correct: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    score_delta: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class KnowledgeBaseBuild(Base):
    __tablename__ = "knowledge_base_builds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    build_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    scope_id: Mapped[str] = mapped_column(String(160), index=True)
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(32), default="planned", index=True)
    pack_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    planned_count: Mapped[int] = mapped_column(Integer, default=0)
    solved_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_count: Mapped[int] = mapped_column(Integer, default=0)
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    is_archived: Mapped[int] = mapped_column(Integer, default=0, index=True)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_primary: Mapped[int] = mapped_column(Integer, default=0, index=True)
    primary_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    activated_from_build_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class KnowledgeBaseBranchCandidate(Base):
    __tablename__ = "knowledge_base_branch_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="planned", index=True)
    source_spot_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    position_family: Mapped[str] = mapped_column(String(64), index=True)
    street: Mapped[str] = mapped_column(String(16), index=True)
    stack_depth: Mapped[str] = mapped_column(String(32), index=True)
    action_line: Mapped[str] = mapped_column(String(160), index=True)
    recommended_scope_name: Mapped[str] = mapped_column(String(160))
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    promoted_build_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    promotion_preset_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    promotion_overrides_json: Mapped[str] = mapped_column(Text, default="{}")
    promotion_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    @property
    def promotion_overrides(self) -> dict:
        try:
            value = json.loads(self.promotion_overrides_json or "{}")
            return value if isinstance(value, dict) else {}
        except json.JSONDecodeError:
            return {}


class KnowledgeBaseCandidateAuditApproval(Base):
    __tablename__ = "knowledge_base_candidate_audit_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    token: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    config_id: Mapped[str] = mapped_column(String(160), index=True)
    intended_action: Mapped[str] = mapped_column(String(64), index=True)
    include_promoted: Mapped[int] = mapped_column(Integer, default=0)
    include_rejected: Mapped[int] = mapped_column(Integer, default=0)
    limit: Mapped[int] = mapped_column(Integer, default=3)
    status: Mapped[str] = mapped_column(String(32), index=True)
    can_run_bulk: Mapped[int] = mapped_column(Integer, default=0)
    queue_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    candidate_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    check_statuses_json: Mapped[str] = mapped_column(Text, default="{}")
    queue_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    @property
    def candidate_ids(self) -> list[str]:
        try:
            value = json.loads(self.candidate_ids_json or "[]")
            return value if isinstance(value, list) else []
        except json.JSONDecodeError:
            return []

    @property
    def check_statuses(self) -> dict:
        try:
            value = json.loads(self.check_statuses_json or "{}")
            return value if isinstance(value, dict) else {}
        except json.JSONDecodeError:
            return {}

    @property
    def queue_snapshot(self) -> dict:
        try:
            value = json.loads(self.queue_snapshot_json or "{}")
            return value if isinstance(value, dict) else {}
        except json.JSONDecodeError:
            return {}

    @property
    def is_used(self) -> bool:
        return self.used_at is not None

    @property
    def is_expired(self) -> bool:
        return self.used_at is None and self.expires_at <= datetime.utcnow()

    @property
    def is_active(self) -> bool:
        return self.used_at is None and self.expires_at > datetime.utcnow() and bool(self.can_run_bulk)


class KnowledgeBaseEvent(Base):
    __tablename__ = "knowledge_base_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    build_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    related_build_id: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="info", index=True)
    message: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
