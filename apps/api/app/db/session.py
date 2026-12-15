from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base


def _load_local_env() -> None:
    root = Path(__file__).resolve().parents[4]
    for name in (".env.local", ".env"):
        path = root / name
        if not path.exists():
            continue
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            os.environ.setdefault(key, value)


_load_local_env()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./pokerbot.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    if DATABASE_URL.startswith("sqlite"):
        with engine.begin() as connection:
            columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(solve_jobs)").fetchall()]
            if "settings_json" not in columns:
                connection.exec_driver_sql("ALTER TABLE solve_jobs ADD COLUMN settings_json TEXT")
            batch_job_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(batch_solve_jobs)").fetchall()]
            _add_sqlite_column(connection, batch_job_columns, "batch_solve_jobs", "cancelled_count", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, batch_job_columns, "batch_solve_jobs", "progress_percent", "FLOAT DEFAULT 0.0")
            _add_sqlite_column(connection, batch_job_columns, "batch_solve_jobs", "items_per_minute", "FLOAT")
            _add_sqlite_column(connection, batch_job_columns, "batch_solve_jobs", "estimated_seconds_remaining", "FLOAT")
            _add_sqlite_column(connection, batch_job_columns, "batch_solve_jobs", "last_processed_spot_id", "VARCHAR(160)")
            batch_item_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(batch_solve_items)").fetchall()]
            _add_sqlite_column(connection, batch_item_columns, "batch_solve_items", "worker_id", "VARCHAR(160)")
            _add_sqlite_column(connection, batch_item_columns, "batch_solve_items", "attempt_count", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, batch_item_columns, "batch_solve_items", "locked_at", "DATETIME")
            _add_sqlite_column(connection, batch_item_columns, "batch_solve_items", "heartbeat_at", "DATETIME")
            study_mark_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(study_marks)").fetchall()]
            _add_sqlite_column(connection, study_mark_columns, "study_marks", "status", "VARCHAR(32) DEFAULT 'open'")
            _add_sqlite_column(connection, study_mark_columns, "study_marks", "last_reviewed_at", "DATETIME")
            _add_sqlite_column(connection, study_mark_columns, "study_marks", "review_count", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, study_mark_columns, "study_marks", "next_review_at", "DATETIME")
            kb_build_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(knowledge_base_builds)").fetchall()]
            _add_sqlite_column(connection, kb_build_columns, "knowledge_base_builds", "is_archived", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, kb_build_columns, "knowledge_base_builds", "archived_at", "DATETIME")
            _add_sqlite_column(connection, kb_build_columns, "knowledge_base_builds", "is_primary", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, kb_build_columns, "knowledge_base_builds", "primary_at", "DATETIME")
            _add_sqlite_column(connection, kb_build_columns, "knowledge_base_builds", "activated_from_build_id", "VARCHAR(160)")
            kb_candidate_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(knowledge_base_branch_candidates)").fetchall()]
            _add_sqlite_column(connection, kb_candidate_columns, "knowledge_base_branch_candidates", "promotion_preset_id", "VARCHAR(64)")
            _add_sqlite_column(connection, kb_candidate_columns, "knowledge_base_branch_candidates", "promotion_overrides_json", "TEXT DEFAULT '{}'")
            _add_sqlite_column(connection, kb_candidate_columns, "knowledge_base_branch_candidates", "promotion_notes", "TEXT")
            approval_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(knowledge_base_candidate_audit_approvals)").fetchall()]
            _add_sqlite_column(connection, approval_columns, "knowledge_base_candidate_audit_approvals", "queue_snapshot_json", "TEXT DEFAULT '{}'")
            mvp_run_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(mvp_run_jobs)").fetchall()]
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "claimed_by", "VARCHAR(160)")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "claimed_at", "DATETIME")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "heartbeat_at", "DATETIME")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "claim_expires_at", "DATETIME")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "attempt_count", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "progress_json", "TEXT")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "last_progress_at", "DATETIME")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "current_chunk_index", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "processed_chunks_count", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "cancel_requested", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "cancel_requested_at", "DATETIME")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "cancel_requested_by", "VARCHAR(160)")
            _add_sqlite_column(connection, mvp_run_columns, "mvp_run_jobs", "cancel_reason", "TEXT")
            alert_state_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(mvp_worker_alert_states)").fetchall()]
            _add_sqlite_column(connection, alert_state_columns, "mvp_worker_alert_states", "assigned_to", "VARCHAR(160)")
            _add_sqlite_column(connection, alert_state_columns, "mvp_worker_alert_states", "assigned_at", "DATETIME")
            _add_sqlite_column(connection, alert_state_columns, "mvp_worker_alert_states", "assigned_by", "VARCHAR(160)")
            notification_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(mvp_alert_notifications)").fetchall()]
            _add_sqlite_column(connection, notification_columns, "mvp_alert_notifications", "attempt_count", "INTEGER DEFAULT 0")
            _add_sqlite_column(connection, notification_columns, "mvp_alert_notifications", "max_attempts", "INTEGER DEFAULT 3")
            _add_sqlite_column(connection, notification_columns, "mvp_alert_notifications", "next_retry_at", "DATETIME")
            _add_sqlite_column(connection, notification_columns, "mvp_alert_notifications", "last_attempt_at", "DATETIME")
            _add_sqlite_column(connection, notification_columns, "mvp_alert_notifications", "dead_letter_at", "DATETIME")
            channel_config_columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(mvp_notification_channel_configs)").fetchall()]
            _add_sqlite_column(connection, channel_config_columns, "mvp_notification_channel_configs", "max_attempts", "INTEGER DEFAULT 3")
            _add_sqlite_column(connection, channel_config_columns, "mvp_notification_channel_configs", "backoff_seconds_json", "TEXT DEFAULT '[60, 300]'")
            primary_count = connection.exec_driver_sql("SELECT COUNT(*) FROM knowledge_base_builds WHERE is_primary = 1").scalar()
            if primary_count == 0:
                known = connection.exec_driver_sql(
                    "SELECT build_id FROM knowledge_base_builds WHERE build_id = 'kb_e24364c48ba9437d' AND COALESCE(is_archived, 0) = 0"
                ).scalar()
                if known:
                    connection.exec_driver_sql(
                        "UPDATE knowledge_base_builds SET is_primary = 1, primary_at = CURRENT_TIMESTAMP WHERE build_id = 'kb_e24364c48ba9437d'"
                    )
                else:
                    fallback = connection.exec_driver_sql(
                        "SELECT build_id FROM knowledge_base_builds WHERE COALESCE(is_archived, 0) = 0 AND status = 'completed' ORDER BY updated_at DESC LIMIT 1"
                    ).scalar()
                    if fallback:
                        connection.exec_driver_sql(
                            "UPDATE knowledge_base_builds SET is_primary = 1, primary_at = CURRENT_TIMESTAMP WHERE build_id = ?",
                            (fallback,),
                        )


def _add_sqlite_column(connection, columns: list[str], table: str, column: str, definition: str) -> None:
    if column not in columns:
        connection.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
