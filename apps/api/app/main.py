from __future__ import annotations

import json
import hashlib
import os
import uuid
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session, object_session

from app.core.action_line_templates import list_action_line_templates
from app.core.batch_runner import run_batch_solve
from app.core.capture_calibration import (
    list_capture_screenshots,
    load_capture_config,
    resolve_capture_screenshot,
    save_capture_config,
    test_capture_regions,
)
from app.core.capture_sessions import capture_session_manager
from app.core.card_recognition import list_card_templates, recognize_card_regions, resolve_card_template, save_card_template
from app.core.decision_engine import CompositeDecisionEngine
from app.core.decision_json_adapter import parse_decision_json
from app.core.decision_response_compact import compact_decision_json_response
from app.core.kb_coverage import calculate_kb_coverage
from app.core.kb_runtime_health import build_kb_runtime_health
from app.core.kb_seed_pack import default_seed_config_path, generate_seed_situations, load_seed_config, run_seed_pack
from app.core.kb_scopes import build_scope_spot_pack_request, get_kb_scope, list_kb_scopes
from app.core.mvp_coverage import build_mvp_coverage, generate_missing_mvp_spots
from app.core.mvp_gate import build_mvp_gate
from app.core.mvp_alert_notifications import build_mvp_alert_notifications
from app.core.mvp_notification_delivery import deliver_mvp_notification, deliver_queued_mvp_notifications
from app.core.mvp_notification_retry import retry_failed_mvp_notifications
from app.core.mvp_notification_scheduler import run_notification_scheduler_once, stop_notification_scheduler
from app.core.mvp_run_jobs import execute_mvp_run_job, parse_mvp_run_progress, parse_mvp_run_result, recover_stuck_mvp_run_jobs, run_queued_mvp_run_jobs
from app.core.mvp_worker_alerts import build_mvp_worker_alerts
from app.core.telegram_alert_actions import answer_telegram_callback_query, edit_telegram_callback_message, process_telegram_alert_callback
from app.core.mvp_scope import (
    MVP_KNOWN_GAPS,
    MVP_QUALITY_RULES,
    MVP_SCOPE_ID,
    MVP_TITLE,
    evaluate_mvp_situation,
)
from app.core.normalization import build_cache_key, normalize_situation
from app.core.recommendation_builder import build_real_recommendation
from app.core.range_profiles import get_range_profile, list_range_profiles
from app.core.solver_quality import SolverQualityResponse, attach_quality_metadata, evaluate_solver_quality
from app.core.spot_library import build_solution_id, build_spot_id, is_demo_solver_kind, is_real_solver_kind
from app.core.spot_matching import find_similar_solution
from app.core.spot_pack_generator import generate_spot_pack, summarize_generated_spots
from app.core.spot_pack_templates import get_spot_pack_template, list_spot_pack_templates
from app.core.state import get_derived_metrics, get_legal_actions
from app.core.situation_parser import parse_situation_text
from app.db.repositories import (
    create_solve_job,
    create_advice_fixture_audit_event,
    create_batch_solve_job,
    create_branch_candidate,
    create_drill_session,
    create_candidate_audit_approval,
    create_knowledge_base_build,
    create_knowledge_base_event,
    create_mvp_run_job,
    create_or_get_solver_config_version,
    create_or_get_spot_definition,
    create_or_get_spot_pack,
    create_or_update_solution_record,
    create_study_mark,
    acknowledge_mvp_worker_alert,
    assign_mvp_worker_alert,
    delete_study_mark,
    apply_review_action,
    get_batch_solve_job,
    get_branch_candidate,
    get_candidate_audit_approval_by_token,
    get_drill_session,
    get_drill_session_item,
    get_knowledge_base_build,
    get_mvp_alert_notification,
    get_or_create_mvp_notification_scheduler_state,
    get_or_create_mvp_notification_channel_config,
    get_mvp_run_job,
    get_solve_job,
    get_solution_record,
    get_solver_config_version,
    get_spot_definition,
    get_study_mark,
    get_spot_pack,
    list_batch_solve_items,
    list_advice_fixture_audit_events,
    list_batch_solve_jobs,
    list_branch_candidates,
    list_candidate_audit_approvals,
    list_drill_session_items,
    list_knowledge_base_builds,
    list_knowledge_base_events,
    list_knowledge_base_events_for_audit_approval,
    list_decision_advisor_events,
    list_decision_inbox_events,
    list_manual_action_events,
    list_mvp_run_events,
    list_mvp_run_jobs,
    list_mvp_alert_notifications,
    list_mvp_notification_channel_configs,
    list_mvp_telegram_message_refs,
    list_retryable_mvp_alert_notifications,
    list_mvp_worker_alert_events,
    list_mvp_worker_statuses,
    list_recent_mvp_run_events,
    list_queued_mvp_run_jobs,
    list_solve_jobs,
    list_solution_records,
    list_solver_config_versions,
    list_spot_pack_items,
    list_spot_packs,
    list_spot_definitions,
    list_study_marks,
    list_review_queue_marks,
    list_study_review_events,
    mark_batch_cancelled,
    mark_batch_paused,
    mark_batch_resumed,
    mark_candidate_audit_approval_used,
    mark_job_done,
    mark_job_failed,
    mark_job_running,
    mark_mvp_alert_notification_sent,
    mark_mvp_alert_notification_skipped,
    mark_mvp_run_cancelled,
    claim_specific_mvp_run_job,
    request_mvp_run_cancel,
    mark_mvp_run_done,
    mark_mvp_run_failed,
    mark_mvp_run_running,
    refresh_batch_counts,
    retry_failed_batch_items,
    read_analysis_from_cache,
    save_analysis_to_cache,
    save_branch_candidate_promotion_plan,
    save_current_solution_to_library,
    save_drill_item_answer,
    skip_drill_session_item,
    snooze_mvp_worker_alert,
    unsnooze_mvp_worker_alert,
    resolve_mvp_worker_alert,
    unassign_mvp_worker_alert,
    update_knowledge_base_build,
    update_branch_candidate,
    update_mvp_notification_channel_config,
    find_existing_branch_candidate,
)
from app.db.session import DATABASE_URL, SessionLocal, get_db, init_db
from app.models.schemas import (
    BatchSolveCreate,
    BatchSolveItemRead,
    BatchSolveRead,
    BatchSolveRunRequest,
    BatchSolveSummary,
    CaptureConfig,
    CaptureConfigResponse,
    CaptureCorrectionDiff,
    CaptureSessionListResponse,
    CaptureSessionRead,
    CaptureSessionStartRequest,
    CaptureSessionTickResult,
    CaptureTickDetailResponse,
    CaptureTickReplayCorrectionResponse,
    CaptureFeedbackTaskCreateRequest,
    CaptureFeedbackTaskListResponse,
    CaptureFeedbackTaskRead,
    CaptureFeedbackTaskStatusRequest,
    CaptureRegressionBatchRunRequest,
    CaptureRegressionBatchRunResponse,
    CaptureRegressionCaseCreateRequest,
    CaptureRegressionCaseListResponse,
    CaptureRegressionCaseRead,
    CaptureRegressionCaseRunResponse,
    CaptureRegressionCheck,
    CaptureRegressionFailureItem,
    CaptureRegressionFailuresResponse,
    CaptureRegressionExportRequest,
    CaptureRegressionExportResponse,
    CaptureRegressionInventoryResponse,
    CaptureRegressionQualityGateResponse,
    CaptureQualityGateCheck,
    CaptureTickHistoryResponse,
    CaptureTickReviewRequest,
    CaptureTickReviewResponse,
    CaptureTickSummary,
    CardRecognitionRequest,
    CardRecognitionResponse,
    CardTemplateListResponse,
    CardTemplateSaveRequest,
    CardTemplateSaveResponse,
    CaptureRegionTestRequest,
    CaptureRegionTestResponse,
    CaptureScreenshotListResponse,
    AdviceFixtureCleanupRequest,
    AdviceFixtureCleanupResponse,
    AdviceFixtureAuditEventListResponse,
    AdviceFixtureAuditEventRead,
    AdviceFixtureAuditSummaryResponse,
    AdviceFixtureSeedRequest,
    AdviceFixtureSeedResponse,
    ActionLineTemplateRead,
    ActionDelta,
    ActionEvaluation,
    DecisionAnalysis,
    DecisionAdvisorHistoryResponse,
    DecisionAdvisorRequest,
    DecisionAdvisorResponse,
    DecisionActionOption,
    DecisionJsonRequest,
    DecisionJsonResponse,
    DecisionResponse,
    DrillRecommendationItem,
    DrillRecommendationRequest,
    DrillRecommendationResponse,
    DrillAnswerRequest,
    DrillAnswerResponse,
    DrillSessionCreateRequest,
    DrillSessionItemRead,
    DrillSessionRead,
    DrillSessionResponse,
    DrillSessionSummary,
    LegalActionsResponse,
    KnowledgeBaseCandidatePlanQueueItem,
    KnowledgeBaseCandidatePlanQueueAuditCheck,
    KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse,
    KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem,
    KnowledgeBaseCandidatePlanQueueAuditApprovalRead,
    KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse,
    KnowledgeBaseCandidatePlanQueueAuditRequest,
    KnowledgeBaseCandidatePlanQueueAuditResponse,
    KnowledgeBaseCandidatePlanQueueBulkActionItem,
    KnowledgeBaseCandidatePlanQueueBulkActionRequest,
    KnowledgeBaseCandidatePlanQueueBulkActionResponse,
    KnowledgeBaseCandidatePlanQueueRequest,
    KnowledgeBaseCandidatePlanQueueResponse,
    KnowledgeBaseBuildCreate,
    KnowledgeBaseBuildArchiveRequest,
    KnowledgeBaseBuildActivateRequest,
    KnowledgeBaseActivationDecisionResponse,
    KnowledgeBaseBranchesResponse,
    KnowledgeBaseBranchRead,
    KnowledgeBaseBranchMatchPreviewResponse,
    KnowledgeBaseSpotRouteDecisionResponse,
    KnowledgeBaseBranchCandidateDraft,
    KnowledgeBaseBranchCandidateCreateRequest,
    KnowledgeBaseBranchCandidateCreateResponse,
    KnowledgeBaseBranchCandidateListResponse,
    KnowledgeBaseBranchCandidateRead,
    KnowledgeBaseBranchCandidateUpdateRequest,
    KnowledgeBaseBranchCandidatePromotionPreviewRequest,
    KnowledgeBaseBranchCandidatePromotionOverrides,
    KnowledgeBaseBranchCandidatePromotionPlanSaveRequest,
    KnowledgeBaseBranchCandidatePromotionPresetRead,
    KnowledgeBaseBranchCandidatePromotionPresetsResponse,
    KnowledgeBaseBranchCandidatePromotionPresetEstimate,
    KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse,
    KnowledgeBaseBranchCandidatePromotionPreviewResponse,
    KnowledgeBaseBranchCandidatePromoteRequest,
    KnowledgeBaseBranchCandidatePromotionResponse,
    KnowledgeBaseBranchCandidateBuildStatusResponse,
    KnowledgeBaseBranchCandidateBuildRunRequest,
    KnowledgeBaseBranchCandidateRetryFailedRequest,
    KnowledgeBaseBranchCandidateFailuresResponse,
    KnowledgeBaseBranchCandidateFailureItem,
    KnowledgeBaseSpotRouteActionRequest,
    KnowledgeBaseSpotRouteActionResponse,
    KnowledgeBaseBuildCompareResponse,
    KnowledgeBaseBuildRead,
    KnowledgeBaseAuditCheck,
    KnowledgeBaseCoverageGapsResponse,
    KnowledgeBaseExpansionPreviewRequest,
    KnowledgeBaseExpansionPreviewResponse,
    KnowledgeBaseInventoryBuild,
    KnowledgeBaseInventoryResponse,
    KnowledgeBaseNextExpansionRecommendation,
    KnowledgeBaseNextExpansionsResponse,
    KnowledgeBasePrimaryAuditResponse,
    KnowledgeBaseReadinessResponse,
    KnowledgeBaseRealAnswerSample,
    KnowledgeBaseRollbackRequest,
    KnowledgeBaseBuildRunRequest,
    KnowledgeBaseBuildSummary,
    KnowledgeBaseEventRead,
    KnowledgeBaseManualActionEventRequest,
    KnowledgeBaseManualActionEventResponse,
    KnowledgeBaseManualActionEventHistoryResponse,
    KnowledgeBaseScopeRead,
    MvpCoverageResponse,
    MvpBatchRunChunkRequest,
    MvpBatchRunChunkResponse,
    MvpBatchStatusResponse,
    MvpMissingCoverageBatchRequest,
    MvpMissingCoverageBatchResponse,
    MvpMissingCoveragePackRequest,
    MvpMissingCoveragePackResponse,
    MvpMissingCoveragePreviewRequest,
    MvpMissingCoveragePreviewResponse,
    MvpAlertNotificationBuildRequest,
    MvpAlertNotificationBuildResponse,
    MvpAlertNotificationListResponse,
    MvpAlertNotificationRead,
    MvpNotificationSchedulerRunRequest,
    MvpNotificationSchedulerRunResponse,
    MvpNotificationSchedulerStateRead,
    MvpNotificationDeliveryRequest,
    MvpNotificationDeliveryResponse,
    MvpNotificationRetryRequest,
    MvpNotificationRetryResponse,
    MvpNotificationChannelConfigListResponse,
    MvpNotificationChannelConfigRead,
    MvpNotificationChannelConfigUpdateRequest,
    MvpTelegramMessageRefListResponse,
    MvpTelegramMessageRefRead,
    MvpGateResponse,
    MvpReadinessResponse,
    MvpRecommendedConfigResponse,
    MvpScopeCheckRequest,
    MvpScopeCheckResponse,
    MvpSolveNextRequest,
    MvpSolveNextResponse,
    MvpRunChunkIteration,
    MvpRunCancelRequest,
    MvpRunEventListResponse,
    MvpRunEventRead,
    MvpRunJobCreateRequest,
    MvpRunJobListResponse,
    MvpRunJobRead,
    MvpRunRecoveryRequest,
    MvpRunRecoveryResponse,
    MvpRunJobStatusResponse,
    MvpRunProgressSnapshot,
    MvpRunUntilLimitRequest,
    MvpRunUntilLimitResponse,
    MvpWorkerStatusListResponse,
    MvpWorkerStatusRead,
    MvpWorkerAlertActionRequest,
    MvpWorkerAlertAssignRequest,
    MvpWorkerAlertEventListResponse,
    MvpWorkerAlertEventRead,
    MvpWorkerAlertResponse,
    MvpWorkerAlertSnoozeRequest,
    MvpWorkerAlertStateRead,
    PokerSituation,
    RangeProfileRead,
    ReviewActionRequest,
    ReviewQueueItem,
    ReviewQueueRequest,
    ReviewQueueResponse,
    LeakBreakdownItem,
    StudyProgressRequest,
    StudyProgressResponse,
    SolverAnalysisRequest,
    SituationParseRequest,
    SituationParseResponse,
    SituationInboxHistoryResponse,
    SituationInboxItem,
    SituationInboxRequest,
    SituationInboxResponse,
    RealAnswerRequest,
    RealAnswerResponse,
    SolverCapability,
    SolverSettings,
    SolverSettingsValidationResponse,
    SolverStatus,
    SolverRuntimeStatus,
    SolutionCompareRequest,
    SolutionCompareResponse,
    SolutionComparisonSide,
    SolutionRecordRead,
    SolutionDetailResponse,
    SolutionLibrarySearchItem,
    SolutionLibrarySearchRequest,
    SolutionLibrarySearchResponse,
    SolutionPackContext,
    SolveJobCreate,
    SolveJobRead,
    SolverConfigCreate,
    SolverConfigRead,
    SpotPackCreateBatchRequest,
    SpotDefinitionCreate,
    SpotDefinitionRead,
    SpotPackGenerateFromTemplateRequest,
    SpotPackGenerateRequest,
    SpotPackItemRead,
    SpotPackPreviewItem,
    SpotPackPreviewResponse,
    SpotPackQuality,
    SpotPackRead,
    SpotPackSummary,
    SpotPackTemplateRead,
    SpotLibrarySaveRequest,
    SpotLibrarySaveResponse,
    StudyMarkCreate,
    StudyMarkRead,
    ValidationResponse,
)
from app.solvers.config import build_solver_status
from app.solvers.external_solver import SolverExecutionError
from app.solvers.registry import get_solver_adapter, get_solver_runtime_status


app = FastAPI(title="PokerBOT Decision API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
decision_engine = CompositeDecisionEngine()

PROMOTION_PRESETS: Dict[str, Dict[str, object]] = {
    "smoke": {
        "label": "Smoke",
        "description": "Tiny preview for checking candidate viability.",
        "overrides": {
            "max_boards": 1,
            "hands_per_board": 1,
            "max_runouts_per_board": 1,
            "board_textures": ["dry"],
            "hero_buckets": ["air"],
            "runout_textures": ["blank"],
        },
    },
    "small": {
        "label": "Small",
        "description": "Small controlled branch for early solving.",
        "overrides": {
            "max_boards": 3,
            "hands_per_board": 2,
            "max_runouts_per_board": 1,
            "board_textures": ["dry", "wet"],
            "hero_buckets": ["top_pair", "air"],
            "runout_textures": ["blank"],
        },
    },
    "standard": {
        "label": "Standard",
        "description": "Default balanced candidate expansion.",
        "overrides": {
            "max_boards": 6,
            "hands_per_board": 3,
            "max_runouts_per_board": 1,
            "board_textures": ["dry", "wet", "paired"],
            "hero_buckets": ["top_pair", "flush_draw", "air"],
            "runout_textures": ["blank", "overcard", "flush_completing"],
        },
    },
    "broad": {
        "label": "Broad",
        "description": "Wider branch coverage for later production runs.",
        "overrides": {
            "max_boards": 12,
            "hands_per_board": 4,
            "max_runouts_per_board": 2,
            "board_textures": ["dry", "wet", "paired"],
            "hero_buckets": ["top_pair", "flush_draw", "straight_draw", "air"],
            "runout_textures": ["blank", "overcard", "flush_completing"],
        },
    },
}
AUDIT_TOKEN_TTL_MINUTES = 15
init_db()


def selected_solver_adapter():
    return get_solver_adapter()


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/knowledge-base/runtime-health")
def read_knowledge_base_runtime_health(db: Session = Depends(get_db)) -> Dict[str, Any]:
    return build_kb_runtime_health(db, Path(__file__).resolve().parents[3], database_url=DATABASE_URL)


@app.get("/mvp/readiness", response_model=MvpReadinessResponse)
def read_mvp_readiness(db: Session = Depends(get_db)) -> MvpReadinessResponse:
    return _build_mvp_readiness(db)


@app.get("/mvp/recommended-config", response_model=MvpRecommendedConfigResponse)
def read_mvp_recommended_config(db: Session = Depends(get_db)) -> MvpRecommendedConfigResponse:
    return _build_mvp_recommended_config(db)


@app.get("/mvp/gate", response_model=MvpGateResponse)
def read_mvp_gate(db: Session = Depends(get_db)) -> MvpGateResponse:
    readiness = _build_mvp_readiness(db)
    coverage = _build_mvp_coverage_payload(db)
    inventory = _build_kb_inventory(db)
    batch_backlog = _build_mvp_batch_backlog(db)
    return MvpGateResponse.model_validate(
        build_mvp_gate(
            readiness=readiness,
            coverage=coverage,
            inventory=inventory,
            batch_backlog=batch_backlog,
        )
    )


@app.post("/mvp/check-situation", response_model=MvpScopeCheckResponse)
def check_mvp_situation(payload: MvpScopeCheckRequest) -> MvpScopeCheckResponse:
    evaluation = evaluate_mvp_situation(payload.situation, payload.settings)
    return MvpScopeCheckResponse(
        scope_id=evaluation.scope_id,
        title=evaluation.title,
        in_scope=evaluation.in_scope,
        exact_gto_allowed=evaluation.exact_gto_allowed,
        reasons=evaluation.reasons,
        blocking_reasons=evaluation.blocking_reasons,
        recommended_next_step=evaluation.recommended_next_step,
        derived=evaluation.derived,
    )


@app.get("/mvp/coverage", response_model=MvpCoverageResponse)
def read_mvp_coverage(db: Session = Depends(get_db)) -> MvpCoverageResponse:
    return MvpCoverageResponse.model_validate(_build_mvp_coverage_payload(db))


@app.post("/mvp/coverage/generate-missing-preview", response_model=MvpMissingCoveragePreviewResponse)
def preview_mvp_missing_coverage(
    payload: MvpMissingCoveragePreviewRequest,
    db: Session = Depends(get_db),
) -> MvpMissingCoveragePreviewResponse:
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    coverage = _build_mvp_coverage_payload(db)
    params, generated, selected_cells = generate_missing_mvp_spots(
        coverage["top_missing_cells"],
        config_id=payload.config_id,
        max_cells=payload.max_cells,
        boards_per_cell=payload.boards_per_cell,
        hands_per_cell=payload.hands_per_cell,
        name=f"MVP missing preview {uuid.uuid4().hex[:8]}",
    )
    existing_spot_ids = {item.spot_id for item in list_spot_definitions(db)}
    sample_spots = [_mvp_generated_spot_preview(item) for item in generated[:10]]
    existing_count = len([item for item in generated if build_spot_id(item.situation) in existing_spot_ids])
    new_count = len(generated) - existing_count
    warnings = []
    if not selected_cells:
        warnings.append("No missing MVP cells were found.")
    if not generated and selected_cells:
        warnings.append("Missing cells were selected, but the generator produced no matching spots.")
    return MvpMissingCoveragePreviewResponse(
        scope_id=MVP_SCOPE_ID,
        selected_cells=selected_cells,
        generated_count=len(generated),
        existing_spot_count=existing_count,
        new_spot_count=new_count,
        generation_request=params.model_dump(mode="json"),
        sample_spots=sample_spots,
        warnings=warnings,
        recommendation="Create a missing coverage pack, then create/run a batch solve." if generated else "No pack is needed yet.",
    )


@app.post("/mvp/coverage/create-missing-pack", response_model=MvpMissingCoveragePackResponse)
def create_mvp_missing_pack(
    payload: MvpMissingCoveragePackRequest,
    db: Session = Depends(get_db),
) -> MvpMissingCoveragePackResponse:
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    coverage = _build_mvp_coverage_payload(db)
    params, generated, selected_cells = generate_missing_mvp_spots(
        coverage["top_missing_cells"],
        config_id=payload.config_id,
        max_cells=payload.max_cells,
        boards_per_cell=payload.boards_per_cell,
        hands_per_cell=payload.hands_per_cell,
        name=f"{payload.name} {uuid.uuid4().hex[:8]}",
    )
    if not generated:
        raise HTTPException(status_code=400, detail="No missing MVP spots could be generated")
    existing_before = {item.spot_id for item in list_spot_definitions(db)}
    pack = create_or_get_spot_pack(db, params, generated)
    items = list_spot_pack_items(db, pack.pack_id)
    new_count = len([item for item in items if item.spot_id not in existing_before])
    warnings = []
    if len({cell["stack_bucket"] for cell in selected_cells}) > 1:
        warnings.append("Only one stack bucket can be created in one spot pack.")
    return MvpMissingCoveragePackResponse(
        scope_id=MVP_SCOPE_ID,
        pack=SpotPackRead.model_validate(pack),
        items=[SpotPackItemRead.model_validate(item) for item in items],
        selected_cells=selected_cells,
        generated_count=len(generated),
        new_spot_count=new_count,
        existing_spot_count=max(0, len(items) - new_count),
        warnings=warnings,
        next_step=f"Create a batch from /spot-packs/{pack.pack_id}/create-batch and run the solver worker.",
    )


@app.post("/mvp/coverage/create-missing-batch", response_model=MvpMissingCoverageBatchResponse)
def create_mvp_missing_batch(
    payload: MvpMissingCoverageBatchRequest,
    db: Session = Depends(get_db),
) -> MvpMissingCoverageBatchResponse:
    return _build_mvp_missing_batch_plan(db, payload)


@app.post("/mvp/solve-next", response_model=MvpSolveNextResponse)
def solve_next_mvp_missing_batch(
    payload: MvpSolveNextRequest,
    db: Session = Depends(get_db),
) -> MvpSolveNextResponse:
    return _build_mvp_solve_next(db, payload)


@app.get("/mvp/batch/{batch_id}/status", response_model=MvpBatchStatusResponse)
def read_mvp_batch_status(batch_id: int, db: Session = Depends(get_db)) -> MvpBatchStatusResponse:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    pack, warnings = _resolve_mvp_pack_for_batch(db, batch)
    return _build_mvp_batch_status(db, batch, pack, warnings)


@app.post("/mvp/batch/{batch_id}/run-chunk", response_model=MvpBatchRunChunkResponse)
def run_mvp_batch_chunk(
    batch_id: int,
    payload: MvpBatchRunChunkRequest,
    db: Session = Depends(get_db),
) -> MvpBatchRunChunkResponse:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    pack, warnings = _resolve_mvp_pack_for_batch(db, batch)
    coverage_before = _build_mvp_coverage_payload(db)
    before = BatchSolveRead.model_validate(batch)
    request = BatchSolveRunRequest(
        max_items=payload.max_items,
        retry_failed=payload.retry_failed,
        stop_on_error=payload.stop_on_error,
    )
    try:
        updated = run_batch_solve(db, batch_id, request, worker_id="mvp-api-runner")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    after = BatchSolveRead.model_validate(updated)
    coverage_after = _build_mvp_coverage_payload(db)
    return MvpBatchRunChunkResponse(
        scope_id=MVP_SCOPE_ID,
        batch=after,
        pack=SpotPackRead.model_validate(pack),
        requested_max_items=payload.max_items,
        processed_count=max(0, (after.done_count + after.failed_count) - (before.done_count + before.failed_count)),
        done_delta=after.done_count - before.done_count,
        failed_delta=after.failed_count - before.failed_count,
        queued_delta=after.queued_count - before.queued_count,
        skipped_delta=after.skipped_count - before.skipped_count,
        coverage_before=_mvp_coverage_summary(coverage_before),
        coverage_after=_mvp_coverage_summary(coverage_after),
        warnings=warnings,
        next_step=_mvp_batch_next_step(after),
    )


@app.post("/mvp/batch/{batch_id}/run-until-limit", response_model=MvpRunUntilLimitResponse)
def run_mvp_batch_until_limit(
    batch_id: int,
    payload: MvpRunUntilLimitRequest,
    db: Session = Depends(get_db),
) -> MvpRunUntilLimitResponse:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return _run_mvp_batch_until_limit(db, batch, payload)


@app.post("/mvp/run-jobs", response_model=MvpRunJobStatusResponse)
def create_mvp_run_job_endpoint(
    payload: MvpRunJobCreateRequest,
    db: Session = Depends(get_db),
) -> MvpRunJobStatusResponse:
    batch = get_batch_solve_job(db, payload.batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    run = create_mvp_run_job(
        db,
        batch_id=payload.batch_id,
        max_chunks=payload.max_chunks,
        max_items_per_chunk=payload.max_items_per_chunk,
        retry_failed=payload.retry_failed,
        stop_on_error=payload.stop_on_error,
        stop_when_queue_empty=payload.stop_when_queue_empty,
    )
    if payload.start_immediately:
        claimed = claim_specific_mvp_run_job(db, run.id, worker_id="api-execute")
        run = execute_mvp_run_job(db, claimed or run, worker_id="api-execute")
    return _mvp_run_job_status_response(run)


@app.get("/mvp/run-jobs", response_model=MvpRunJobListResponse)
def list_mvp_run_job_endpoint(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)) -> MvpRunJobListResponse:
    runs = list_mvp_run_jobs(db, limit=limit)
    return MvpRunJobListResponse(runs=[_mvp_run_job_read(run) for run in runs], total_count=len(runs))


@app.get("/mvp/run-events", response_model=MvpRunEventListResponse)
def list_mvp_run_events_endpoint(
    limit: int = Query(default=50, ge=1, le=500),
    event_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> MvpRunEventListResponse:
    events = list_recent_mvp_run_events(db, limit=limit, event_type=event_type)
    return MvpRunEventListResponse(events=[_mvp_run_event_read(event) for event in events], total_count=len(events))


@app.post("/mvp/run-jobs/recover-stuck", response_model=MvpRunRecoveryResponse)
def recover_stuck_mvp_run_job_endpoint(
    payload: MvpRunRecoveryRequest,
    db: Session = Depends(get_db),
) -> MvpRunRecoveryResponse:
    return recover_stuck_mvp_run_jobs(
        db,
        max_age_seconds=payload.max_age_seconds,
        dry_run=payload.dry_run,
        limit=payload.limit,
    )


@app.get("/mvp/run-jobs/{run_id}", response_model=MvpRunJobStatusResponse)
def read_mvp_run_job_endpoint(run_id: int, db: Session = Depends(get_db)) -> MvpRunJobStatusResponse:
    run = get_mvp_run_job(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="MVP run job not found")
    return _mvp_run_job_status_response(run)


@app.get("/mvp/run-jobs/{run_id}/progress", response_model=Optional[MvpRunProgressSnapshot])
def read_mvp_run_job_progress_endpoint(run_id: int, db: Session = Depends(get_db)) -> Optional[MvpRunProgressSnapshot]:
    run = get_mvp_run_job(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="MVP run job not found")
    return parse_mvp_run_progress(run)


@app.get("/mvp/run-jobs/{run_id}/events", response_model=MvpRunEventListResponse)
def list_mvp_run_job_events_endpoint(
    run_id: int,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> MvpRunEventListResponse:
    run = get_mvp_run_job(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="MVP run job not found")
    events = list_mvp_run_events(db, run_id=run_id, limit=limit)
    return MvpRunEventListResponse(events=[_mvp_run_event_read(event) for event in events], total_count=len(events))


@app.post("/mvp/run-jobs/{run_id}/execute", response_model=MvpRunJobStatusResponse)
def execute_mvp_run_job_endpoint(run_id: int, db: Session = Depends(get_db)) -> MvpRunJobStatusResponse:
    run = get_mvp_run_job(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="MVP run job not found")
    if run.status != "queued":
        return _mvp_run_job_status_response(run, warnings=[f"Run job is already {run.status}; it was not executed again."])
    claimed = claim_specific_mvp_run_job(db, run.id, worker_id="api-execute")
    if claimed is None:
        return _mvp_run_job_status_response(run, warnings=["Run job is already claimed by another worker; it was not executed."])
    return _mvp_run_job_status_response(execute_mvp_run_job(db, claimed, worker_id="api-execute"))


@app.post("/mvp/run-jobs/{run_id}/cancel", response_model=MvpRunJobStatusResponse)
def cancel_mvp_run_job_endpoint(
    run_id: int,
    payload: Optional[MvpRunCancelRequest] = None,
    db: Session = Depends(get_db),
) -> MvpRunJobStatusResponse:
    run = get_mvp_run_job(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="MVP run job not found")
    requested_by = payload.requested_by if payload is not None else "api"
    reason = payload.reason if payload is not None else None
    if run.status == "queued":
        requested = request_mvp_run_cancel(db, run, requested_by=requested_by, reason=reason)
        return _mvp_run_job_status_response(mark_mvp_run_cancelled(db, requested, stopped_reason="cancelled_before_execution"))
    if run.status == "running":
        requested = request_mvp_run_cancel(db, run, requested_by=requested_by, reason=reason)
        return _mvp_run_job_status_response(
            requested,
            warnings=["Cancellation requested. The worker will stop after the current safe checkpoint."],
        )
    return _mvp_run_job_status_response(run, warnings=[f"Run job is already {run.status}; it was not changed."])


@app.get("/mvp/workers", response_model=MvpWorkerStatusListResponse)
def list_mvp_worker_status_endpoint(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)) -> MvpWorkerStatusListResponse:
    workers = list_mvp_worker_statuses(db, limit=limit)
    queued_count = len(list_queued_mvp_run_jobs(db, limit=1000))
    return MvpWorkerStatusListResponse(
        workers=[_mvp_worker_status_read(worker) for worker in workers],
        total_count=len(workers),
        queued_run_jobs_count=queued_count,
    )


@app.get("/mvp/workers/alerts", response_model=MvpWorkerAlertResponse)
def list_mvp_worker_alerts_endpoint(
    stale_worker_seconds: int = Query(default=120, ge=30, le=86400),
    stuck_job_seconds: int = Query(default=300, ge=30, le=86400),
    limit: int = Query(default=50, ge=1, le=200),
    include_snoozed: bool = Query(default=False),
    assigned_to: Optional[str] = Query(default=None),
    only_unassigned: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> MvpWorkerAlertResponse:
    return build_mvp_worker_alerts(
        db,
        stale_worker_seconds=stale_worker_seconds,
        stuck_job_seconds=stuck_job_seconds,
        limit=limit,
        include_snoozed=include_snoozed,
        assigned_to=assigned_to,
        only_unassigned=only_unassigned,
    )


@app.get("/mvp/workers/alert-events", response_model=MvpWorkerAlertEventListResponse)
def list_mvp_worker_alert_events_endpoint(
    limit: int = Query(default=20, ge=1, le=500),
    alert_id: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    actor: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> MvpWorkerAlertEventListResponse:
    events = list_mvp_worker_alert_events(db, limit=limit, alert_id=alert_id, event_type=event_type, actor=actor)
    return MvpWorkerAlertEventListResponse(events=[_mvp_worker_alert_event_read(event) for event in events], total_count=len(events))


@app.get("/mvp/workers/alerts/{alert_id}/events", response_model=MvpWorkerAlertEventListResponse)
def list_mvp_worker_alert_events_for_alert_endpoint(
    alert_id: str,
    limit: int = Query(default=20, ge=1, le=500),
    db: Session = Depends(get_db),
) -> MvpWorkerAlertEventListResponse:
    events = list_mvp_worker_alert_events(db, limit=limit, alert_id=alert_id)
    return MvpWorkerAlertEventListResponse(events=[_mvp_worker_alert_event_read(event) for event in events], total_count=len(events))


@app.post("/mvp/workers/alerts/{alert_id}/acknowledge", response_model=MvpWorkerAlertStateRead)
def acknowledge_mvp_worker_alert_endpoint(
    alert_id: str,
    payload: MvpWorkerAlertActionRequest,
    db: Session = Depends(get_db),
) -> MvpWorkerAlertStateRead:
    return _mvp_worker_alert_state_read(acknowledge_mvp_worker_alert(db, alert_id, actor=payload.actor, note=payload.note))


@app.post("/mvp/workers/alerts/{alert_id}/snooze", response_model=MvpWorkerAlertStateRead)
def snooze_mvp_worker_alert_endpoint(
    alert_id: str,
    payload: MvpWorkerAlertSnoozeRequest,
    db: Session = Depends(get_db),
) -> MvpWorkerAlertStateRead:
    return _mvp_worker_alert_state_read(snooze_mvp_worker_alert(db, alert_id, actor=payload.actor, minutes=payload.minutes, note=payload.note))


@app.post("/mvp/workers/alerts/{alert_id}/unsnooze", response_model=MvpWorkerAlertStateRead)
def unsnooze_mvp_worker_alert_endpoint(
    alert_id: str,
    payload: MvpWorkerAlertActionRequest,
    db: Session = Depends(get_db),
) -> MvpWorkerAlertStateRead:
    return _mvp_worker_alert_state_read(unsnooze_mvp_worker_alert(db, alert_id, actor=payload.actor, note=payload.note))


@app.post("/mvp/workers/alerts/{alert_id}/resolve", response_model=MvpWorkerAlertStateRead)
def resolve_mvp_worker_alert_endpoint(
    alert_id: str,
    payload: MvpWorkerAlertActionRequest,
    db: Session = Depends(get_db),
) -> MvpWorkerAlertStateRead:
    return _mvp_worker_alert_state_read(resolve_mvp_worker_alert(db, alert_id, actor=payload.actor, note=payload.note))


@app.post("/mvp/workers/alerts/{alert_id}/assign", response_model=MvpWorkerAlertStateRead)
def assign_mvp_worker_alert_endpoint(
    alert_id: str,
    payload: MvpWorkerAlertAssignRequest,
    db: Session = Depends(get_db),
) -> MvpWorkerAlertStateRead:
    return _mvp_worker_alert_state_read(assign_mvp_worker_alert(db, alert_id, actor=payload.actor, assigned_to=payload.assigned_to, note=payload.note))


@app.post("/mvp/workers/alerts/{alert_id}/unassign", response_model=MvpWorkerAlertStateRead)
def unassign_mvp_worker_alert_endpoint(
    alert_id: str,
    payload: MvpWorkerAlertActionRequest,
    db: Session = Depends(get_db),
) -> MvpWorkerAlertStateRead:
    return _mvp_worker_alert_state_read(unassign_mvp_worker_alert(db, alert_id, actor=payload.actor, note=payload.note))


@app.get("/mvp/workers/notifications", response_model=MvpAlertNotificationListResponse)
def list_mvp_alert_notifications_endpoint(
    limit: int = Query(default=20, ge=1, le=500),
    status: Optional[str] = Query(default=None),
    recipient: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> MvpAlertNotificationListResponse:
    notifications = list_mvp_alert_notifications(db, limit=limit, status=status, recipient=recipient, channel=channel)
    return MvpAlertNotificationListResponse(notifications=[_mvp_alert_notification_read(item) for item in notifications], total_count=len(notifications))


@app.post("/mvp/workers/notifications/build", response_model=MvpAlertNotificationBuildResponse)
def build_mvp_alert_notifications_endpoint(
    payload: MvpAlertNotificationBuildRequest,
    db: Session = Depends(get_db),
) -> MvpAlertNotificationBuildResponse:
    notifications, skipped_count = build_mvp_alert_notifications(db, recipient=payload.recipient, channel=payload.channel, limit=payload.limit)
    return MvpAlertNotificationBuildResponse(
        created_count=len(notifications),
        skipped_count=skipped_count,
        notifications=[_mvp_alert_notification_read(item) for item in notifications],
    )


@app.post("/mvp/workers/notifications/{notification_id}/mark-sent", response_model=MvpAlertNotificationRead)
def mark_mvp_alert_notification_sent_endpoint(notification_id: int, db: Session = Depends(get_db)) -> MvpAlertNotificationRead:
    notification = get_mvp_alert_notification(db, notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="MVP alert notification not found")
    return _mvp_alert_notification_read(mark_mvp_alert_notification_sent(db, notification))


@app.post("/mvp/workers/notifications/{notification_id}/mark-skipped", response_model=MvpAlertNotificationRead)
def mark_mvp_alert_notification_skipped_endpoint(notification_id: int, db: Session = Depends(get_db)) -> MvpAlertNotificationRead:
    notification = get_mvp_alert_notification(db, notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="MVP alert notification not found")
    return _mvp_alert_notification_read(mark_mvp_alert_notification_skipped(db, notification))


@app.post("/mvp/workers/notifications/deliver", response_model=MvpNotificationDeliveryResponse)
def deliver_mvp_alert_notifications_endpoint(
    payload: MvpNotificationDeliveryRequest,
    db: Session = Depends(get_db),
) -> MvpNotificationDeliveryResponse:
    return deliver_queued_mvp_notifications(db, limit=payload.limit, channel=payload.channel)


@app.post("/mvp/workers/notifications/{notification_id}/deliver", response_model=MvpNotificationDeliveryResponse)
def deliver_single_mvp_alert_notification_endpoint(
    notification_id: int,
    db: Session = Depends(get_db),
) -> MvpNotificationDeliveryResponse:
    item = deliver_mvp_notification(db, notification_id)
    return MvpNotificationDeliveryResponse(
        processed_count=1,
        sent_count=1 if item.status_after == "sent" else 0,
        skipped_count=1 if item.status_after == "skipped" else 0,
        failed_count=1 if item.status_after == "failed" else 0,
        items=[item],
    )


@app.get("/mvp/workers/notifications/retryable", response_model=MvpAlertNotificationListResponse)
def list_retryable_mvp_alert_notifications_endpoint(
    limit: int = Query(default=20, ge=1, le=500),
    channel: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> MvpAlertNotificationListResponse:
    notifications = list_retryable_mvp_alert_notifications(db, limit=limit, channel=channel)
    return MvpAlertNotificationListResponse(notifications=[_mvp_alert_notification_read(item) for item in notifications], total_count=len(notifications))


@app.post("/mvp/workers/notifications/retry-failed", response_model=MvpNotificationRetryResponse)
def retry_failed_mvp_alert_notifications_endpoint(
    payload: MvpNotificationRetryRequest,
    db: Session = Depends(get_db),
) -> MvpNotificationRetryResponse:
    return retry_failed_mvp_notifications(db, limit=payload.limit, channel=payload.channel)


@app.get("/mvp/workers/notifications/channel-configs", response_model=MvpNotificationChannelConfigListResponse)
def list_mvp_notification_channel_configs_endpoint(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> MvpNotificationChannelConfigListResponse:
    configs = list_mvp_notification_channel_configs(db, limit=limit)
    return MvpNotificationChannelConfigListResponse(configs=[_mvp_notification_channel_config_read(item) for item in configs], total_count=len(configs))


@app.get("/mvp/workers/notifications/channel-configs/{channel}/{recipient}", response_model=MvpNotificationChannelConfigRead)
def read_mvp_notification_channel_config_endpoint(
    channel: str,
    recipient: str,
    db: Session = Depends(get_db),
) -> MvpNotificationChannelConfigRead:
    return _mvp_notification_channel_config_read(get_or_create_mvp_notification_channel_config(db, channel, recipient))


@app.put("/mvp/workers/notifications/channel-configs/{channel}/{recipient}", response_model=MvpNotificationChannelConfigRead)
def update_mvp_notification_channel_config_endpoint(
    channel: str,
    recipient: str,
    payload: MvpNotificationChannelConfigUpdateRequest,
    db: Session = Depends(get_db),
) -> MvpNotificationChannelConfigRead:
    config = get_or_create_mvp_notification_channel_config(db, channel, recipient)
    return _mvp_notification_channel_config_read(
        update_mvp_notification_channel_config(
            db,
            config,
            enabled=payload.enabled,
            min_severity=payload.min_severity,
            max_per_run=payload.max_per_run,
            max_attempts=payload.max_attempts,
            backoff_seconds=payload.backoff_seconds,
            dry_run=payload.dry_run,
            metadata=payload.metadata,
        )
    )


@app.get("/mvp/workers/notifications/scheduler", response_model=MvpNotificationSchedulerStateRead)
def read_mvp_notification_scheduler_endpoint(
    scheduler_id: str = Query(default="dashboard-scheduler"),
    db: Session = Depends(get_db),
) -> MvpNotificationSchedulerStateRead:
    return _mvp_notification_scheduler_state_read(get_or_create_mvp_notification_scheduler_state(db, scheduler_id))


@app.post("/mvp/workers/notifications/scheduler/run-once", response_model=MvpNotificationSchedulerRunResponse)
def run_mvp_notification_scheduler_once_endpoint(
    payload: MvpNotificationSchedulerRunRequest,
    db: Session = Depends(get_db),
) -> MvpNotificationSchedulerRunResponse:
    state, notifications, skipped_count = run_notification_scheduler_once(
        db,
        scheduler_id=payload.scheduler_id,
        recipient=payload.recipient,
        channel=payload.channel,
        limit=payload.limit,
        interval_seconds=payload.interval_seconds,
    )
    return MvpNotificationSchedulerRunResponse(
        state=_mvp_notification_scheduler_state_read(state),
        created_count=len(notifications),
        skipped_count=skipped_count,
        notifications=[_mvp_alert_notification_read(item) for item in notifications],
    )


@app.post("/mvp/workers/notifications/scheduler/stop", response_model=MvpNotificationSchedulerStateRead)
def stop_mvp_notification_scheduler_endpoint(
    scheduler_id: str = Query(default="dashboard-scheduler"),
    db: Session = Depends(get_db),
) -> MvpNotificationSchedulerStateRead:
    return _mvp_notification_scheduler_state_read(stop_notification_scheduler(db, scheduler_id=scheduler_id))


@app.post("/integrations/telegram/webhook")
async def telegram_webhook_endpoint(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    expected_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET")
    if expected_secret:
        actual_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if actual_secret != expected_secret:
            raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret")

    update = await request.json()
    callback_query = update.get("callback_query") or {}
    if not callback_query:
        return {"ok": True, "handled": False, "message": "No callback query."}

    try:
        result = process_telegram_alert_callback(db, update)
    except ValueError as exc:
        callback_id = str(callback_query.get("id") or "")
        answer_telegram_callback_query(callback_id, "Unsupported alert action.")
        return {"ok": False, "handled": False, "message": str(exc)}

    callback_id = str(callback_query.get("id") or "")
    answer_telegram_callback_query(callback_id, result.message)
    message_update = edit_telegram_callback_message(callback_query, result) if result.ok else None
    return {
        "ok": result.ok,
        "handled": True,
        "action": result.action,
        "alert_id": result.alert_id,
        "actor": result.actor,
        "status": result.status,
        "role": result.role,
        "message": result.message,
        "message_updated": bool(message_update and message_update.updated),
        "message_update_error": message_update.error if message_update else None,
    }


@app.get("/integrations/telegram/message-refs", response_model=MvpTelegramMessageRefListResponse)
def list_telegram_message_refs_endpoint(
    alert_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> MvpTelegramMessageRefListResponse:
    refs = list_mvp_telegram_message_refs(db, alert_id=alert_id, limit=limit)
    return MvpTelegramMessageRefListResponse(refs=[_mvp_telegram_message_ref_read(ref) for ref in refs], total_count=len(refs))


@app.get("/mvp/workers/{worker_id}", response_model=MvpWorkerStatusRead)
def read_mvp_worker_status_endpoint(worker_id: str, db: Session = Depends(get_db)) -> MvpWorkerStatusRead:
    worker = next((item for item in list_mvp_worker_statuses(db, limit=100) if item.worker_id == worker_id), None)
    if worker is None:
        raise HTTPException(status_code=404, detail="MVP worker not found")
    return _mvp_worker_status_read(worker)


@app.get("/capture/config", response_model=CaptureConfigResponse)
def read_capture_config() -> CaptureConfigResponse:
    config, path, exists = load_capture_config()
    return CaptureConfigResponse(
        config=CaptureConfig.model_validate(config),
        path=str(path),
        exists=exists,
        using_example=not exists,
    )


@app.put("/capture/config", response_model=CaptureConfigResponse)
def update_capture_config(payload: CaptureConfig) -> CaptureConfigResponse:
    path = save_capture_config(payload.model_dump(mode="json"))
    return CaptureConfigResponse(
        config=payload,
        path=str(path),
        exists=True,
        using_example=False,
    )


@app.get("/capture/screenshots", response_model=CaptureScreenshotListResponse)
def read_capture_screenshots(limit: int = 20) -> CaptureScreenshotListResponse:
    items = list_capture_screenshots(limit=max(1, min(limit, 100)))
    return CaptureScreenshotListResponse(items=items, total_count=len(items))


@app.get("/capture/screenshots/{filename}")
def read_capture_screenshot_file(filename: str) -> FileResponse:
    try:
        path = resolve_capture_screenshot(filename)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Screenshot not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return FileResponse(path)


@app.post("/capture/test-regions", response_model=CaptureRegionTestResponse)
def test_capture_region_ocr(payload: CaptureRegionTestRequest) -> CaptureRegionTestResponse:
    config = payload.config.model_dump(mode="json") if payload.config else load_capture_config()[0]
    regions = [region.model_dump(mode="json") for region in payload.regions] if payload.regions is not None else None
    try:
        result = test_capture_regions(payload.screenshot_filename, config, regions, payload.run_ocr)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Screenshot not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return CaptureRegionTestResponse.model_validate(result)


@app.post("/capture/recognize-cards", response_model=CardRecognitionResponse)
def recognize_capture_cards(payload: CardRecognitionRequest) -> CardRecognitionResponse:
    config = payload.config.model_dump(mode="json") if payload.config else load_capture_config()[0]
    regions = [region.model_dump(mode="json") for region in payload.regions] if payload.regions is not None else None
    try:
        result = recognize_card_regions(payload.screenshot_filename, config, regions, payload.expected_cards_by_region)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Screenshot not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return CardRecognitionResponse.model_validate(result)


@app.get("/capture/card-templates", response_model=CardTemplateListResponse)
def read_capture_card_templates(template_dir: Optional[str] = None) -> CardTemplateListResponse:
    try:
        result = list_card_templates(template_dir)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return CardTemplateListResponse.model_validate(result)


@app.get("/capture/card-templates/{template_type}/{template_key}")
def read_capture_card_template_file(template_type: str, template_key: str, template_dir: Optional[str] = None) -> FileResponse:
    try:
        path = resolve_card_template(template_type, template_key, template_dir)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Template not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return FileResponse(path)


@app.post("/capture/card-templates", response_model=CardTemplateSaveResponse)
def create_capture_card_template(payload: CardTemplateSaveRequest) -> CardTemplateSaveResponse:
    config = payload.config.model_dump(mode="json") if payload.config else load_capture_config()[0]
    try:
        result = save_card_template(
            payload.screenshot_filename,
            config,
            payload.region.model_dump(mode="json"),
            payload.segment_index,
            payload.template_type,
            payload.template_key,
            payload.roi.model_dump(mode="json"),
            payload.template_dir,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Screenshot not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return CardTemplateSaveResponse.model_validate(result)


@app.post("/capture/sessions/start", response_model=CaptureSessionRead)
def start_capture_session(payload: CaptureSessionStartRequest) -> CaptureSessionRead:
    config = payload.config.model_dump(mode="json") if payload.config else load_capture_config()[0]
    session = capture_session_manager.start(
        config,
        interval_ms=payload.interval_ms,
        auto_ocr=payload.auto_ocr,
        auto_recognize_cards=payload.auto_recognize_cards,
        auto_send_inbox=payload.auto_send_inbox,
        inbox_sender=_capture_session_inbox_sender,
        decision_advisor=_capture_session_decision_advisor,
        tick_recorder=_record_capture_tick_event,
    )
    return CaptureSessionRead.model_validate(session)


@app.get("/capture/sessions", response_model=CaptureSessionListResponse)
def read_capture_sessions() -> CaptureSessionListResponse:
    sessions = [CaptureSessionRead.model_validate(item) for item in capture_session_manager.list()]
    return CaptureSessionListResponse(sessions=sessions, total_count=len(sessions))


@app.get("/capture/sessions/{session_id}", response_model=CaptureSessionRead)
def read_capture_session(session_id: str) -> CaptureSessionRead:
    try:
        return CaptureSessionRead.model_validate(capture_session_manager.read(session_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Capture session not found") from exc


@app.get("/capture/sessions/{session_id}/last-tick", response_model=Optional[CaptureSessionTickResult])
def read_capture_session_last_tick(session_id: str) -> Optional[CaptureSessionTickResult]:
    try:
        result = capture_session_manager.last_tick(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Capture session not found") from exc
    return CaptureSessionTickResult.model_validate(result) if result else None


@app.get("/capture/sessions/{session_id}/ticks", response_model=CaptureTickHistoryResponse)
def read_capture_session_ticks(
    session_id: str,
    limit: int = 50,
    decision_status: Optional[str] = None,
    has_warnings: Optional[bool] = None,
    needs_review: Optional[bool] = None,
    db: Session = Depends(get_db),
) -> CaptureTickHistoryResponse:
    return _build_capture_tick_history_response(
        db,
        limit=limit,
        session_id=session_id,
        decision_status=decision_status,
        has_warnings=has_warnings,
        needs_review=needs_review,
    )


@app.post("/capture/sessions/{session_id}/tick", response_model=CaptureSessionTickResult)
def run_capture_session_tick_now(session_id: str) -> CaptureSessionTickResult:
    try:
        result = capture_session_manager.tick(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Capture session not found") from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Screenshot not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return CaptureSessionTickResult.model_validate(result)


@app.post("/capture/sessions/{session_id}/stop", response_model=CaptureSessionRead)
def stop_capture_session(session_id: str) -> CaptureSessionRead:
    try:
        return CaptureSessionRead.model_validate(capture_session_manager.stop(session_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Capture session not found") from exc


@app.get("/capture/ticks", response_model=CaptureTickHistoryResponse)
def read_capture_ticks(
    limit: int = 50,
    decision_status: Optional[str] = None,
    has_warnings: Optional[bool] = None,
    needs_review: Optional[bool] = None,
    source: Optional[str] = None,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> CaptureTickHistoryResponse:
    return _build_capture_tick_history_response(
        db,
        limit=limit,
        session_id=session_id,
        source=source,
        decision_status=decision_status,
        has_warnings=has_warnings,
        needs_review=needs_review,
    )


@app.get("/capture/ticks/{source_ref}", response_model=CaptureTickDetailResponse)
def read_capture_tick_detail(source_ref: str, db: Session = Depends(get_db)) -> CaptureTickDetailResponse:
    detail = _capture_tick_detail(db, source_ref)
    if detail is None:
        raise HTTPException(status_code=404, detail="Capture tick not found")
    return detail


@app.post("/capture/ticks/{source_ref}/review", response_model=CaptureTickReviewResponse)
def review_capture_tick(source_ref: str, payload: CaptureTickReviewRequest, db: Session = Depends(get_db)) -> CaptureTickReviewResponse:
    detail = _capture_tick_detail(db, source_ref)
    if detail is None:
        raise HTTPException(status_code=404, detail="Capture tick not found")
    metadata = {
        "source_ref": source_ref,
        "review_status": payload.review_status,
        "review_reason": payload.review_status,
        "notes": payload.notes,
        "corrected_text": payload.corrected_text,
        "corrected_cards": payload.corrected_cards,
        "corrected_situation": payload.corrected_situation.model_dump(mode="json") if payload.corrected_situation else None,
        "correction_source": payload.correction_source,
        "expected_best_action": payload.expected_best_action,
        "expected_action_notes": payload.expected_action_notes,
        "quality_label": payload.quality_label,
        "actor": payload.actor,
    }
    event = _record_kb_event(
        db,
        event_type="capture_tick_review",
        status=payload.review_status,
        message=f"Capture tick {source_ref} review: {payload.review_status}.",
        metadata=metadata,
    )
    reviewed_at = event.created_at
    return CaptureTickReviewResponse(
        source_ref=source_ref,
        review_status=payload.review_status,
        review_reason=payload.review_status,
        notes=payload.notes,
        corrected_text=payload.corrected_text,
        corrected_cards=payload.corrected_cards,
        corrected_situation=payload.corrected_situation,
        correction_source=payload.correction_source,
        expected_best_action=payload.expected_best_action,
        expected_action_notes=payload.expected_action_notes,
        quality_label=payload.quality_label,
        reviewed_at=reviewed_at,
        reviewed_by=payload.actor,
    )


@app.post("/capture/ticks/{source_ref}/replay-correction", response_model=CaptureTickReplayCorrectionResponse)
def replay_capture_tick_correction(source_ref: str, db: Session = Depends(get_db)) -> CaptureTickReplayCorrectionResponse:
    detail = _capture_tick_detail(db, source_ref)
    if detail is None:
        raise HTTPException(status_code=404, detail="Capture tick not found")
    return _replay_capture_tick_correction(detail)


@app.post("/capture/ticks/{source_ref}/feedback-task", response_model=CaptureFeedbackTaskRead)
def create_capture_feedback_task(source_ref: str, payload: CaptureFeedbackTaskCreateRequest, db: Session = Depends(get_db)) -> CaptureFeedbackTaskRead:
    detail = _capture_tick_detail(db, source_ref)
    if detail is None:
        raise HTTPException(status_code=404, detail="Capture tick not found")
    task_type = payload.task_type or _feedback_task_type_from_review(detail.review_reason)
    metadata = {
        "source_ref": source_ref,
        "task_type": task_type,
        "status": "open",
        "priority": payload.priority,
        "reason": payload.reason or detail.review_reason,
        "suggested_action": payload.suggested_action or _feedback_task_suggestion(task_type),
        "payload": {
            "decision_status": detail.tick.decision_status,
            "missing_fields": detail.tick.missing_fields,
            "warnings": detail.tick.warnings,
            "review_status": detail.review_status,
            "review_reason": detail.review_reason,
        },
        "actor": payload.actor,
    }
    event = _record_kb_event(
        db,
        event_type="capture_feedback_task",
        status="open",
        message=f"Capture feedback task for {source_ref}: {task_type}.",
        metadata=metadata,
    )
    return _capture_feedback_task_from_event(event, metadata)


@app.get("/capture/feedback-tasks", response_model=CaptureFeedbackTaskListResponse)
def read_capture_feedback_tasks(
    task_type: Optional[str] = None,
    status: Optional[str] = None,
    priority_min: Optional[int] = None,
    source_ref: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> CaptureFeedbackTaskListResponse:
    tasks = _list_capture_feedback_tasks(db, task_type=task_type, status=status, priority_min=priority_min, source_ref=source_ref, limit=limit)
    status_counts: Dict[str, int] = {}
    type_counts: Dict[str, int] = {}
    for task in tasks:
        status_counts[task.status] = status_counts.get(task.status, 0) + 1
        type_counts[task.task_type] = type_counts.get(task.task_type, 0) + 1
    return CaptureFeedbackTaskListResponse(items=tasks, total_count=len(tasks), status_counts=status_counts, type_counts=type_counts)


@app.post("/capture/feedback-tasks/{task_id}/status", response_model=CaptureFeedbackTaskRead)
def update_capture_feedback_task_status(task_id: int, payload: CaptureFeedbackTaskStatusRequest, db: Session = Depends(get_db)) -> CaptureFeedbackTaskRead:
    task = next((item for item in _list_capture_feedback_tasks(db, limit=1000) if item.task_id == task_id), None)
    if task is None:
        raise HTTPException(status_code=404, detail="Capture feedback task not found")
    metadata = {
        "source_ref": task.source_ref,
        "task_type": task.task_type,
        "status": payload.status,
        "priority": task.priority,
        "reason": task.reason,
        "suggested_action": task.suggested_action,
        "payload": {**task.payload, "status_notes": payload.notes},
        "actor": payload.actor,
        "parent_task_id": task_id,
    }
    event = _record_kb_event(
        db,
        event_type="capture_feedback_task_status",
        status=payload.status,
        message=f"Capture feedback task {task_id} status: {payload.status}.",
        metadata=metadata,
    )
    return _capture_feedback_task_from_event(event, metadata, task_id=task_id)


@app.post("/capture/ticks/{source_ref}/regression-case", response_model=CaptureRegressionCaseRead)
def create_capture_regression_case(source_ref: str, payload: CaptureRegressionCaseCreateRequest, db: Session = Depends(get_db)) -> CaptureRegressionCaseRead:
    detail = _capture_tick_detail(db, source_ref)
    if detail is None:
        raise HTTPException(status_code=404, detail="Capture tick not found")
    case_type = payload.case_type or _regression_case_type_from_review(detail)
    case_id = f"cap_reg_{uuid.uuid4().hex[:12]}"
    expected_situation = detail.corrected_situation or detail.tick.situation
    expected_valid = bool(expected_situation or (detail.tick.parse_result and detail.tick.parse_result.valid))
    if detail.corrected_text and detail.corrected_situation is None:
        parsed = parse_situation_text(detail.corrected_text, _defaults_from_tick_situation(detail.tick.situation))
        expected_situation = parsed["situation"] or expected_situation
        expected_valid = bool(parsed["valid"])
    metadata = {
        "case_id": case_id,
        "source_ref": source_ref,
        "case_type": case_type,
        "quality_label": detail.quality_label,
        "input_text": detail.corrected_text or detail.tick.text,
        "expected_situation": expected_situation.model_dump(mode="json") if expected_situation else None,
        "expected_cards": detail.corrected_cards or _cards_by_region(detail.tick.card_regions),
        "expected_best_action": detail.expected_best_action or _best_action_key(detail.tick.advisor_response.model_dump(mode="json") if detail.tick.advisor_response else None),
        "expected_missing_fields": detail.tick.missing_fields if case_type == "capture_quality_sample" else [],
        "expected_valid": expected_valid,
        "tags": payload.tags,
        "created_by": payload.actor,
    }
    event = _record_kb_event(
        db,
        event_type="capture_regression_case",
        status="created",
        message=f"Capture regression case {case_id}: {case_type}.",
        metadata=metadata,
    )
    return _capture_regression_case_from_event(event, metadata)


@app.get("/capture/regression-cases", response_model=CaptureRegressionCaseListResponse)
def read_capture_regression_cases(
    case_type: Optional[str] = None,
    quality_label: Optional[str] = None,
    source_ref: Optional[str] = None,
    tag: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
) -> CaptureRegressionCaseListResponse:
    cases = _list_capture_regression_cases(db, case_type=case_type, quality_label=quality_label, source_ref=source_ref, tag=tag, limit=limit)
    type_counts: Dict[str, int] = {}
    quality_counts: Dict[str, int] = {}
    for case in cases:
        type_counts[case.case_type] = type_counts.get(case.case_type, 0) + 1
        if case.quality_label:
            quality_counts[case.quality_label] = quality_counts.get(case.quality_label, 0) + 1
    return CaptureRegressionCaseListResponse(items=cases, total_count=len(cases), type_counts=type_counts, quality_counts=quality_counts)


@app.post("/capture/regression-cases/{case_id}/run", response_model=CaptureRegressionCaseRunResponse)
def run_capture_regression_case(case_id: str, db: Session = Depends(get_db)) -> CaptureRegressionCaseRunResponse:
    case = next((item for item in _list_capture_regression_cases(db, limit=1000) if item.case_id == case_id), None)
    if case is None:
        raise HTTPException(status_code=404, detail="Capture regression case not found")
    result = _run_capture_regression_case(case)
    _record_capture_regression_run(db, result)
    return result


@app.post("/capture/regression-cases/run", response_model=CaptureRegressionBatchRunResponse)
def run_capture_regression_cases(payload: CaptureRegressionBatchRunRequest, db: Session = Depends(get_db)) -> CaptureRegressionBatchRunResponse:
    cases = _list_capture_regression_cases(db, case_type=payload.case_type, quality_label=payload.quality_label, tag=payload.tag, limit=payload.limit)
    results = []
    for case in cases:
        result = _run_capture_regression_case(case)
        _record_capture_regression_run(db, result)
        results.append(result)
    passed = sum(1 for result in results if result.passed)
    failed = len(results) - passed
    pass_rate = round(passed / len(results), 4) if results else 0.0
    return CaptureRegressionBatchRunResponse(total=len(results), passed=passed, failed=failed, pass_rate=pass_rate, results=results)


@app.post("/capture/regression-cases/export", response_model=CaptureRegressionExportResponse)
def export_capture_regression_cases(payload: CaptureRegressionExportRequest, db: Session = Depends(get_db)) -> CaptureRegressionExportResponse:
    cases = _list_capture_regression_cases(db, case_type=payload.case_type, quality_label=payload.quality_label, tag=payload.tag, limit=payload.limit)
    try:
        return _export_capture_regression_cases(cases, target_dir=payload.target_dir, overwrite=payload.overwrite)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/capture/regression-inventory", response_model=CaptureRegressionInventoryResponse)
def read_capture_regression_inventory(db: Session = Depends(get_db)) -> CaptureRegressionInventoryResponse:
    return _build_capture_regression_inventory(db)


@app.get("/capture/regression-quality-gate", response_model=CaptureRegressionQualityGateResponse)
def read_capture_regression_quality_gate(db: Session = Depends(get_db)) -> CaptureRegressionQualityGateResponse:
    return _build_capture_regression_quality_gate(db)


@app.get("/capture/regression-failures", response_model=CaptureRegressionFailuresResponse)
def read_capture_regression_failures(limit: int = 50, db: Session = Depends(get_db)) -> CaptureRegressionFailuresResponse:
    items = _capture_regression_failures(db, limit=max(1, min(limit, 200)))
    return CaptureRegressionFailuresResponse(items=items, total_count=len(items))


@app.post("/validate-situation", response_model=ValidationResponse)
def validate_situation(situation: PokerSituation) -> ValidationResponse:
    return ValidationResponse(valid=True, situation=situation)


@app.post("/legal-actions", response_model=LegalActionsResponse)
def legal_actions(situation: PokerSituation) -> LegalActionsResponse:
    return LegalActionsResponse(
        legal_actions=get_legal_actions(situation),
        metrics=get_derived_metrics(situation),
    )


@app.post("/analyze-decision", response_model=DecisionAnalysis)
def analyze_decision(
    situation: PokerSituation,
    db: Session = Depends(get_db),
) -> DecisionAnalysis:
    return decision_engine.analyze(situation, db)


@app.post("/solver/analyze", response_model=DecisionAnalysis)
def solver_analyze(
    payload: SolverAnalysisRequest,
    db: Session = Depends(get_db),
) -> DecisionAnalysis:
    cache_key = None
    try:
        from app.core.normalization import build_cache_key
        from app.db.repositories import read_analysis_from_cache

        cache_key = build_cache_key(payload.situation, payload.settings)
        cached = read_analysis_from_cache(db, cache_key)
        if cached is not None:
            return attach_quality_metadata(cached, payload.situation)
        analysis = attach_quality_metadata(selected_solver_adapter().solve(payload.situation, payload.settings), payload.situation)
        save_analysis_to_cache(db, payload.situation, analysis, payload.settings)
        return analysis
    except SolverExecutionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/real-answer", response_model=RealAnswerResponse)
def real_answer(payload: RealAnswerRequest, db: Session = Depends(get_db)) -> RealAnswerResponse:
    unsupported_reason = _real_answer_unsupported_reason(payload.situation)
    if unsupported_reason:
        return RealAnswerResponse(status="unsupported", source="unsupported", message=unsupported_reason)

    spot = create_or_get_spot_definition(db, payload.situation)
    config = create_or_get_solver_config_version(
        db,
        payload.settings,
        payload.config_name,
        payload.solver_kind,
        payload.solver_version,
    )
    solution_id = build_solution_id(spot.spot_id, config.config_id)
    archived_only_solution_ids = _archived_only_solution_ids(db)
    solution = _best_ready_solution_for_spot(db, spot.spot_id, config, archived_only_solution_ids)
    if solution is not None and solution.status == "done":
        config = get_solver_config_version(db, solution.config_id) or config
        solution_id = solution.solution_id
        detail = _build_solution_detail_response(db, spot, config, solution)
        analysis = detail.analysis
        branch = _resolve_solution_branch(db, solution)
        return RealAnswerResponse(
            status="ready",
            source="library",
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=solution_id,
            detail=detail,
            analysis=analysis,
            recommendation=build_real_recommendation(analysis, "ready", "library"),
            **_solver_answer_fields(config, solution),
            **_branch_answer_fields(branch),
            message="Готовое решение найдено в библиотеке.",
        )
    requested_solution = get_solution_record(db, build_solution_id(spot.spot_id, config.config_id))
    if requested_solution is not None and requested_solution.status in {"queued", "running"}:
        return RealAnswerResponse(
            status="queued",
            source="queued",
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=requested_solution.solution_id,
            **_solver_answer_fields(config),
            message=f"Решение уже имеет статус {requested_solution.status}.",
        )

    cached = read_analysis_from_cache(db, build_cache_key(payload.situation, payload.settings))
    if cached is not None:
        analysis = attach_quality_metadata(cached, payload.situation)
        return RealAnswerResponse(
            status="ready",
            source="cache",
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=solution_id,
            analysis=analysis,
            recommendation=build_real_recommendation(analysis, "ready", "cache"),
            **_solver_answer_fields(config),
            message="Быстрый ответ найден в decision cache.",
        )

    if payload.allow_similar:
        spots_by_id = {item.spot_id: item for item in list_spot_definitions(db)}
        configs_by_id = {item.config_id: item for item in list_solver_config_versions(db)}
        similar = find_similar_solution(
            payload.situation,
            config.settings_hash,
            config.solver_kind,
            [solution for solution in list_solution_records(db) if solution.solution_id not in archived_only_solution_ids],
            spots_by_id,
            configs_by_id,
            payload.min_similarity,
            _primary_solution_ids(db),
        )
        if similar is not None:
            matched_spot = get_spot_definition(db, similar.spot_id)
            matched_config = get_solver_config_version(db, similar.config_id)
            matched_solution = get_solution_record(db, similar.solution_id)
            detail = _build_solution_detail_response(db, matched_spot, matched_config, matched_solution)
            analysis = detail.analysis
            queued_job = create_solve_job(db, payload.situation, payload.solver_kind, payload.settings) if payload.queue_if_similar else None
            return RealAnswerResponse(
                status="similar",
                source="similar_library",
                spot_id=spot.spot_id,
                config_id=config.config_id,
                solution_id=solution_id,
                job_id=queued_job.id if queued_job else None,
                job=_solve_job_read(queued_job) if queued_job else None,
                similarity_score=similar.similarity_score,
                matched_spot_id=similar.spot_id,
                matched_solution_id=similar.solution_id,
                match_reasons=similar.reasons,
                match_warnings=similar.warnings,
                detail=detail,
                analysis=analysis,
                recommendation=build_real_recommendation(analysis, "similar", "similar_library", similar.similarity_score),
                **_solver_answer_fields(matched_config, matched_solution),
                **_branch_answer_fields(_resolve_solution_branch(db, matched_solution)),
                message="Точного решения нет. Найдено похожее сохраненное решение.",
            )

    if payload.auto_queue:
        job = create_solve_job(db, payload.situation, payload.solver_kind, payload.settings)
        job_read = _solve_job_read(job)
        return RealAnswerResponse(
            status="queued",
            source="queued",
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=solution_id,
            job_id=job.id,
            job=job_read,
            **_solver_answer_fields(config),
            message="Готового решения нет, задача поставлена в очередь solver.",
        )

    if payload.allow_mock_fallback:
        analysis = decision_engine.analyze(payload.situation, db, payload.settings)
        return RealAnswerResponse(
            status="fallback",
            source="mock_fallback",
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=solution_id,
            analysis=analysis,
            recommendation=build_real_recommendation(analysis, "fallback", "mock_fallback"),
            solver_kind="mock_fallback",
            is_demo_solver=True,
            message="Показан fallback-анализ. Это не настоящее GTO solver-решение.",
        )

    return RealAnswerResponse(
        status="no_solution",
        source="none",
        spot_id=spot.spot_id,
        config_id=config.config_id,
        solution_id=solution_id,
        **_solver_answer_fields(config),
        message="Готового решения нет. Включите auto_queue или fallback, чтобы продолжить.",
    )


@app.post("/decision/recommend", response_model=DecisionAdvisorResponse)
def recommend_decision(payload: DecisionAdvisorRequest, db: Session = Depends(get_db)) -> DecisionAdvisorResponse:
    answer = real_answer(
        RealAnswerRequest(
            situation=payload.situation,
            settings=payload.settings,
            solver_kind=payload.solver_kind,
            solver_version=payload.solver_version,
            config_name=payload.config_name,
            auto_queue=payload.auto_queue,
            allow_mock_fallback=payload.allow_mock_fallback,
            allow_similar=payload.allow_similar,
            queue_if_similar=payload.queue_if_similar,
            min_similarity=payload.min_similarity,
        ),
        db,
    )
    normalized_spot = asdict(normalize_situation(payload.situation, payload.settings))
    response = _build_decision_advisor_response(payload, answer, normalized_spot)
    event = _record_decision_advisor_event(db, payload, response)
    return response.model_copy(update={"decision_id": event.id})


@app.post("/decision/advice", response_model=DecisionResponse)
def advise_decision(payload: DecisionAdvisorRequest, db: Session = Depends(get_db)) -> DecisionResponse:
    advisor = recommend_decision(payload, db)
    return _build_decision_response(advisor)


@app.post("/decision/from-json", response_model=DecisionJsonResponse)
def advise_decision_from_json(payload: DecisionJsonRequest, db: Session = Depends(get_db)) -> DecisionJsonResponse:
    raw_payload = payload.model_dump(mode="json")
    parsed = parse_decision_json(raw_payload)
    if not parsed.valid or parsed.situation is None:
        return DecisionJsonResponse(
            status="invalid",
            source="none",
            missing_fields=parsed.missing_fields,
            errors=parsed.errors,
            warnings=parsed.warnings,
            summary_ru="JSON ситуации неполный или некорректный. Исправьте поля и повторите запрос.",
            explanation_ru="Без стеков, ставок, позиции, банка, карт и истории действий нельзя дать надежный GTO-like ответ.",
            derived_input=parsed.derived,
        )

    advisor_payload = DecisionAdvisorRequest(
        situation=parsed.situation,
        settings=payload.settings,
        solver_kind=payload.solver_kind,
        solver_version=payload.solver_version,
        config_name=payload.config_name,
        auto_queue=payload.auto_queue,
        allow_mock_fallback=payload.allow_mock_fallback,
        allow_similar=payload.allow_similar,
        queue_if_similar=payload.queue_if_similar,
        min_similarity=payload.min_similarity,
        actor=payload.actor,
        request_label=payload.request_label,
    )
    advisor = recommend_decision(advisor_payload, db)
    decision = _build_decision_response(advisor)
    return _build_decision_json_response(decision, parsed)


@app.post("/decision/from-json/compact")
def advise_compact_decision_from_json(payload: DecisionJsonRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    return compact_decision_json_response(advise_decision_from_json(payload, db))


@app.post("/debug/advice-fixture-seed", response_model=AdviceFixtureSeedResponse)
def seed_advice_fixture(
    payload: AdviceFixtureSeedRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AdviceFixtureSeedResponse:
    _require_debug_advice_fixture_access(request, "seed")
    spot = create_or_get_spot_definition(db, payload.situation)
    config = create_or_get_solver_config_version(
        db,
        payload.settings,
        payload.config_name,
        payload.solver_kind,
        payload.solver_version,
    )
    solution_id = build_solution_id(spot.spot_id, config.config_id)
    existing = get_solution_record(db, solution_id)
    if existing is not None and not payload.overwrite_existing:
        _record_advice_fixture_audit_event(
            db,
            request=request,
            action="seed",
            payload=payload,
            result_status="already_exists",
            success=True,
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=existing.solution_id,
            reason="Solution record already exists; seed left it unchanged.",
        )
        return AdviceFixtureSeedResponse(
            case_id=payload.case_id,
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=existing.solution_id,
            status="already_exists",
        )
    if existing is not None and payload.overwrite_existing and not _solution_has_cleanup_tag(existing, payload.cleanup_tag):
        _record_advice_fixture_audit_event(
            db,
            request=request,
            action="seed",
            payload=payload,
            result_status="overwrite_rejected",
            success=False,
            spot_id=spot.spot_id,
            config_id=config.config_id,
            solution_id=existing.solution_id,
            reason="Refusing to overwrite non-seeded solution record.",
        )
        raise HTTPException(status_code=409, detail="Refusing to overwrite non-seeded solution record.")
    analysis = _analysis_with_seed_metadata(payload.analysis, payload.case_id, payload.seed_run_id, payload.cleanup_tag)
    solution = create_or_update_solution_record(db, spot.spot_id, config.config_id, analysis)
    _record_advice_fixture_audit_event(
        db,
        request=request,
        action="seed",
        payload=payload,
        result_status="seeded",
        success=True,
        spot_id=spot.spot_id,
        config_id=config.config_id,
        solution_id=solution.solution_id,
        reason="Solution record seeded for advice fixture smoke.",
    )
    return AdviceFixtureSeedResponse(
        case_id=payload.case_id,
        spot_id=spot.spot_id,
        config_id=config.config_id,
        solution_id=solution.solution_id,
    )


@app.post("/debug/advice-fixture-cleanup", response_model=AdviceFixtureCleanupResponse)
def cleanup_advice_fixture(
    payload: AdviceFixtureCleanupRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AdviceFixtureCleanupResponse:
    _require_debug_advice_fixture_access(request, "cleanup")
    solution = get_solution_record(db, payload.solution_id)
    if solution is None:
        _record_advice_fixture_audit_event(
            db,
            request=request,
            action="cleanup",
            payload=payload,
            result_status="not_found",
            success=True,
            solution_id=payload.solution_id,
            reason="Solution record was already absent.",
        )
        return AdviceFixtureCleanupResponse(
            case_id=payload.case_id,
            solution_id=payload.solution_id,
            cleanup_mode=payload.cleanup_mode,
            status="not_found",
            warnings=["Solution record was already absent."],
        )
    warnings = _cleanup_safety_warnings(solution, payload)
    if warnings:
        _record_advice_fixture_audit_event(
            db,
            request=request,
            action="cleanup",
            payload=payload,
            result_status="skipped",
            success=False,
            spot_id=solution.spot_id,
            config_id=solution.config_id,
            solution_id=solution.solution_id,
            reason="; ".join(warnings),
        )
        return AdviceFixtureCleanupResponse(
            case_id=payload.case_id,
            solution_id=payload.solution_id,
            cleanup_mode=payload.cleanup_mode,
            status="skipped",
            warnings=warnings,
        )
    if payload.cleanup_mode == "noop":
        _record_advice_fixture_audit_event(
            db,
            request=request,
            action="cleanup",
            payload=payload,
            result_status="noop",
            success=True,
            spot_id=solution.spot_id,
            config_id=solution.config_id,
            solution_id=solution.solution_id,
            reason="Cleanup path validated without changing data.",
        )
        return AdviceFixtureCleanupResponse(
            case_id=payload.case_id,
            solution_id=payload.solution_id,
            cleanup_mode=payload.cleanup_mode,
            status="noop",
        )
    if payload.cleanup_mode == "archive_seeded":
        solution.status = "failed"
        solution.error = "archived_seeded_fixture"
        solution.updated_at = datetime.utcnow()
        db.commit()
        _record_advice_fixture_audit_event(
            db,
            request=request,
            action="cleanup",
            payload=payload,
            result_status="archived",
            success=True,
            spot_id=solution.spot_id,
            config_id=solution.config_id,
            solution_id=solution.solution_id,
            reason="Seeded solution archived through failed status marker.",
        )
        return AdviceFixtureCleanupResponse(
            case_id=payload.case_id,
            solution_id=payload.solution_id,
            cleanup_mode=payload.cleanup_mode,
            status="archived",
            archived=True,
        )
    spot_id = solution.spot_id
    config_id = solution.config_id
    solution_id = solution.solution_id
    db.delete(solution)
    db.commit()
    _record_advice_fixture_audit_event(
        db,
        request=request,
        action="cleanup",
        payload=payload,
        result_status="deleted",
        success=True,
        spot_id=spot_id,
        config_id=config_id,
        solution_id=solution_id,
        reason="Seeded solution deleted by advice fixture cleanup.",
    )
    return AdviceFixtureCleanupResponse(
        case_id=payload.case_id,
        solution_id=payload.solution_id,
        cleanup_mode=payload.cleanup_mode,
        status="deleted",
        deleted=True,
    )


@app.get("/debug/advice-fixture-audit", response_model=AdviceFixtureAuditEventListResponse)
def read_advice_fixture_audit(
    request: Request,
    case_id: Optional[str] = None,
    seed_run_id: Optional[str] = None,
    action: Optional[str] = Query(default=None, pattern="^(seed|cleanup)$"),
    success: Optional[bool] = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> AdviceFixtureAuditEventListResponse:
    _require_debug_advice_fixture_access(request, "audit")
    events = list_advice_fixture_audit_events(
        db,
        case_id=case_id,
        seed_run_id=seed_run_id,
        action=action,
        success=success,
        limit=limit,
    )
    return AdviceFixtureAuditEventListResponse(
        events=[AdviceFixtureAuditEventRead.model_validate(event) for event in events],
        total_count=len(events),
    )


@app.get("/debug/advice-fixture-audit/summary", response_model=AdviceFixtureAuditSummaryResponse)
def read_advice_fixture_audit_summary(
    request: Request,
    case_id: Optional[str] = None,
    seed_run_id: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
) -> AdviceFixtureAuditSummaryResponse:
    _require_debug_advice_fixture_access(request, "audit summary")
    events = list_advice_fixture_audit_events(
        db,
        case_id=case_id,
        seed_run_id=seed_run_id,
        limit=limit,
    )
    event_reads = [AdviceFixtureAuditEventRead.model_validate(event) for event in events]
    action_counts: Dict[str, int] = {}
    status_counts: Dict[str, int] = {}
    case_ids: Set[str] = set()
    seed_run_ids: Set[str] = set()
    success_count = 0
    latest_event_at = None
    for event in event_reads:
        action_counts[event.action] = action_counts.get(event.action, 0) + 1
        status_counts[event.result_status] = status_counts.get(event.result_status, 0) + 1
        if event.success:
            success_count += 1
        case_ids.add(event.case_id)
        if event.seed_run_id:
            seed_run_ids.add(event.seed_run_id)
        if latest_event_at is None or event.created_at > latest_event_at:
            latest_event_at = event.created_at
    return AdviceFixtureAuditSummaryResponse(
        total_count=len(event_reads),
        action_counts=action_counts,
        status_counts=status_counts,
        success_count=success_count,
        failure_count=len(event_reads) - success_count,
        case_ids=sorted(case_ids),
        seed_run_ids=sorted(seed_run_ids),
        latest_event_at=latest_event_at,
        events=event_reads,
    )


@app.get("/decision/recent", response_model=DecisionAdvisorHistoryResponse)
def read_recent_decisions(
    limit: int = 50,
    actor: Optional[str] = None,
    status: Optional[str] = None,
    source: Optional[str] = None,
    db: Session = Depends(get_db),
) -> DecisionAdvisorHistoryResponse:
    events = list_decision_advisor_events(
        db,
        limit=max(1, min(limit, 200)),
        actor=actor,
        status=status,
        source=source,
    )
    actor_counts: Dict[str, int] = {}
    status_counts: Dict[str, int] = {}
    source_counts: Dict[str, int] = {}
    for event in events:
        metadata = _event_metadata(event)
        event_actor = str(metadata.get("actor") or "unknown_operator")
        event_status = str(metadata.get("status") or "unknown")
        event_source = str(metadata.get("source") or "unknown")
        actor_counts[event_actor] = actor_counts.get(event_actor, 0) + 1
        status_counts[event_status] = status_counts.get(event_status, 0) + 1
        source_counts[event_source] = source_counts.get(event_source, 0) + 1
    return DecisionAdvisorHistoryResponse(
        events=[KnowledgeBaseEventRead.model_validate(event) for event in events],
        actor_counts=actor_counts,
        status_counts=status_counts,
        source_counts=source_counts,
        total_count=len(events),
    )


@app.post("/decision/parse-situation", response_model=SituationParseResponse)
def parse_decision_situation(payload: SituationParseRequest, db: Session = Depends(get_db)) -> SituationParseResponse:
    parsed = parse_situation_text(payload.text, payload.defaults.model_dump(mode="json", exclude_none=True))
    response = SituationParseResponse(
        valid=parsed["valid"],
        situation=parsed["situation"],
        confidence=parsed["confidence"],
        confidence_level=parsed["confidence_level"],
        warnings=parsed["warnings"],
        missing_fields=parsed["missing_fields"],
        errors=parsed["errors"],
        parsed_fields=parsed["parsed_fields"],
    )
    if payload.save_draft:
        event = _record_situation_parse_event(db, payload, response)
        response = response.model_copy(update={"draft_event_id": event.id})
    return response


@app.post("/decision/inbox", response_model=SituationInboxResponse)
def create_decision_inbox_item(payload: SituationInboxRequest, db: Session = Depends(get_db)) -> SituationInboxResponse:
    duplicate = _find_duplicate_inbox_event(db, payload)
    if duplicate is not None:
        return _inbox_item_from_event(duplicate).model_copy(update={"status": "duplicate"})
    response = _build_inbox_response(payload)
    event = _record_decision_inbox_event(db, payload, response)
    return response.model_copy(update={"inbox_id": event.id, "created_at": event.created_at})


@app.get("/decision/inbox", response_model=SituationInboxHistoryResponse)
def read_decision_inbox(
    limit: int = 50,
    source: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
) -> SituationInboxHistoryResponse:
    events = list_decision_inbox_events(db, limit=max(1, min(limit, 200)), source=source, status=status)
    items = [_inbox_item_from_event(event) for event in events]
    status_counts: Dict[str, int] = {}
    source_counts: Dict[str, int] = {}
    for item in items:
        status_counts[item.status] = status_counts.get(item.status, 0) + 1
        source_counts[item.source] = source_counts.get(item.source, 0) + 1
    return SituationInboxHistoryResponse(
        items=items,
        status_counts=status_counts,
        source_counts=source_counts,
        total_count=len(items),
    )


@app.post("/solver/validate-settings", response_model=SolverSettingsValidationResponse)
def validate_solver_settings(settings: SolverSettings) -> SolverSettingsValidationResponse:
    return SolverSettingsValidationResponse(valid=True, settings=settings)


@app.post("/solver/capability", response_model=SolverCapability)
def solver_capability(payload: Dict[str, Any]) -> SolverCapability:
    situation_payload = payload.get("situation") if "situation" in payload else payload
    situation = PokerSituation.model_validate(situation_payload)
    return selected_solver_adapter().explain_capability(situation)


@app.get("/solver/status", response_model=SolverStatus)
def solver_status() -> SolverStatus:
    adapter = selected_solver_adapter()
    return build_solver_status(selected_adapter=adapter.name)


@app.get("/solver/runtime-status", response_model=SolverRuntimeStatus)
def solver_runtime_status() -> SolverRuntimeStatus:
    return SolverRuntimeStatus.model_validate(get_solver_runtime_status())


@app.post("/solver/debug/quality-check", response_model=SolverQualityResponse)
def solver_debug_quality_check(situation: PokerSituation) -> SolverQualityResponse:
    try:
        analysis = selected_solver_adapter().solve(situation)
    except SolverExecutionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    analysis = attach_quality_metadata(analysis, situation)
    return SolverQualityResponse(
        analysis=analysis,
        quality=evaluate_solver_quality(analysis, situation),
    )


@app.post("/spot-library/spots", response_model=SpotDefinitionRead)
def create_spot_definition(payload: SpotDefinitionCreate, db: Session = Depends(get_db)) -> SpotDefinitionRead:
    return SpotDefinitionRead.model_validate(create_or_get_spot_definition(db, payload.situation))


@app.get("/spot-library/spots", response_model=List[SpotDefinitionRead])
def read_spot_definitions(db: Session = Depends(get_db)) -> List[SpotDefinitionRead]:
    return [SpotDefinitionRead.model_validate(row) for row in list_spot_definitions(db)]


@app.get("/spot-library/spots/{spot_id}", response_model=SpotDefinitionRead)
def read_spot_definition(spot_id: str, db: Session = Depends(get_db)) -> SpotDefinitionRead:
    row = next((item for item in list_spot_definitions(db) if item.spot_id == spot_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="Spot not found")
    return SpotDefinitionRead.model_validate(row)


@app.get("/spot-library/spots/{spot_id}/detail", response_model=SolutionDetailResponse)
def read_spot_solution_detail(spot_id: str, config_id: str, db: Session = Depends(get_db)) -> SolutionDetailResponse:
    spot = get_spot_definition(db, spot_id)
    config = get_solver_config_version(db, config_id)
    if spot is None:
        raise HTTPException(status_code=404, detail="Spot not found")
    if config is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    solution = get_solution_record(db, build_solution_id(spot_id, config_id))
    return _build_solution_detail_response(db, spot, config, solution)


@app.post("/spot-library/configs", response_model=SolverConfigRead)
def create_solver_config(payload: SolverConfigCreate, db: Session = Depends(get_db)) -> SolverConfigRead:
    return SolverConfigRead.model_validate(
        create_or_get_solver_config_version(
            db,
            payload.settings,
            payload.name,
            payload.solver_kind,
            payload.solver_version,
        )
    )


@app.get("/spot-library/configs", response_model=List[SolverConfigRead])
def read_solver_configs(db: Session = Depends(get_db)) -> List[SolverConfigRead]:
    return [SolverConfigRead.model_validate(row) for row in list_solver_config_versions(db)]


@app.get("/spot-library/solutions", response_model=List[SolutionRecordRead])
def read_solution_records(db: Session = Depends(get_db)) -> List[SolutionRecordRead]:
    return [SolutionRecordRead.model_validate(row) for row in list_solution_records(db)]


@app.get("/spot-library/solutions/{solution_id}", response_model=SolutionRecordRead)
def read_solution_record(solution_id: str, db: Session = Depends(get_db)) -> SolutionRecordRead:
    row = get_solution_record(db, solution_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Solution not found")
    return SolutionRecordRead.model_validate(row)


@app.get("/spot-library/solutions/{solution_id}/detail", response_model=SolutionDetailResponse)
def read_solution_detail(solution_id: str, db: Session = Depends(get_db)) -> SolutionDetailResponse:
    solution = get_solution_record(db, solution_id)
    if solution is None:
        raise HTTPException(status_code=404, detail="Solution not found")
    spot = get_spot_definition(db, solution.spot_id)
    config = get_solver_config_version(db, solution.config_id)
    if spot is None:
        raise HTTPException(status_code=404, detail="Spot not found")
    if config is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _build_solution_detail_response(db, spot, config, solution)


@app.post("/spot-library/save-current", response_model=SpotLibrarySaveResponse)
def save_current_to_spot_library(
    payload: SpotLibrarySaveRequest,
    db: Session = Depends(get_db),
) -> SpotLibrarySaveResponse:
    spot, config, solution = save_current_solution_to_library(
        db,
        payload.situation,
        payload.settings,
        payload.analysis,
        payload.solver_kind,
        payload.solver_version,
        payload.config_name,
    )
    return SpotLibrarySaveResponse(
        spot=SpotDefinitionRead.model_validate(spot),
        config=SolverConfigRead.model_validate(config),
        solution=SolutionRecordRead.model_validate(solution),
    )


@app.post("/spot-library/search", response_model=SolutionLibrarySearchResponse)
def search_spot_library(payload: SolutionLibrarySearchRequest, db: Session = Depends(get_db)) -> SolutionLibrarySearchResponse:
    items: list[SolutionLibrarySearchItem] = []
    for pack in list_spot_packs(db):
        if payload.street and pack.street != payload.street:
            continue
        if payload.position_family and pack.position_family != payload.position_family:
            continue
        for pack_item in list_spot_pack_items(db, pack.pack_id):
            tags = json.loads(pack_item.tags_json)
            if not _library_tags_match(tags, payload):
                continue
            solution_id = build_solution_id(pack_item.spot_id, pack.config_id)
            solution = get_solution_record(db, solution_id)
            batch_status = _latest_batch_item_status(db, pack_item.spot_id, solution_id)
            status = solution.status if solution is not None else batch_status
            if not _library_status_matches(status, solution, payload.solved_status):
                continue
            if payload.quality_status and (solution is None or solution.quality_status != payload.quality_status):
                continue
            spot = get_spot_definition(db, pack_item.spot_id)
            if spot is None:
                continue
            items.append(_build_solution_search_item(pack, pack_item, tags, spot, solution, status))

    total_count = len(items)
    page = items[payload.offset : payload.offset + payload.limit]
    return SolutionLibrarySearchResponse(total_count=total_count, limit=payload.limit, offset=payload.offset, items=page)


@app.post("/spot-library/compare", response_model=SolutionCompareResponse)
def compare_spot_solutions(payload: SolutionCompareRequest, db: Session = Depends(get_db)) -> SolutionCompareResponse:
    spot = get_spot_definition(db, payload.spot_id)
    base_config = get_solver_config_version(db, payload.base_config_id)
    compare_config = get_solver_config_version(db, payload.compare_config_id)
    if spot is None:
        raise HTTPException(status_code=404, detail="Spot not found")
    if base_config is None:
        raise HTTPException(status_code=404, detail="Base solver config not found")
    if compare_config is None:
        raise HTTPException(status_code=404, detail="Compare solver config not found")

    base_solution = get_solution_record(db, build_solution_id(payload.spot_id, payload.base_config_id))
    compare_solution = get_solution_record(db, build_solution_id(payload.spot_id, payload.compare_config_id))
    base_side = _build_comparison_side(db, payload.spot_id, base_config, base_solution)
    compare_side = _build_comparison_side(db, payload.spot_id, compare_config, compare_solution)
    deltas = _build_action_deltas(base_side.action_evaluations, compare_side.action_evaluations)
    return SolutionCompareResponse(
        spot_id=payload.spot_id,
        base=base_side,
        compare=compare_side,
        deltas=deltas,
        summary=_comparison_summary(base_side, compare_side, deltas),
    )


@app.post("/study-marks", response_model=StudyMarkRead)
def create_study_mark_endpoint(payload: StudyMarkCreate, db: Session = Depends(get_db)) -> StudyMarkRead:
    try:
        return StudyMarkRead.model_validate(create_study_mark(db, payload))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/study-marks", response_model=List[StudyMarkRead])
def read_study_marks(mark_type: str = None, spot_id: str = None, config_id: str = None, db: Session = Depends(get_db)) -> List[StudyMarkRead]:
    return [StudyMarkRead.model_validate(mark) for mark in list_study_marks(db, mark_type=mark_type, spot_id=spot_id, config_id=config_id)]


@app.delete("/study-marks/{mark_id}", response_model=dict)
def delete_study_mark_endpoint(mark_id: int, db: Session = Depends(get_db)) -> dict:
    mark = get_study_mark(db, mark_id)
    if mark is None:
        raise HTTPException(status_code=404, detail="Study mark not found")
    delete_study_mark(db, mark)
    return {"deleted": True}


@app.post("/study-review/queue", response_model=ReviewQueueResponse)
def read_review_queue(payload: ReviewQueueRequest, db: Session = Depends(get_db)) -> ReviewQueueResponse:
    marks = [_normalize_study_mark_defaults(mark) for mark in list_review_queue_marks(db, payload.mark_types, payload.status)]
    sorted_marks = sorted(marks, key=_review_queue_sort_key)
    if payload.due_only:
        sorted_marks = [mark for mark in sorted_marks if _study_mark_due_now(mark)]
    total_count = len(sorted_marks)
    open_count = len([mark for mark in marks if mark.status == "open"])
    due_count = len([mark for mark in marks if _study_mark_due_now(mark)])
    page = sorted_marks[payload.offset : payload.offset + payload.limit]
    return ReviewQueueResponse(
        total_count=total_count,
        open_count=open_count,
        due_count=due_count,
        limit=payload.limit,
        offset=payload.offset,
        items=[ReviewQueueItem(mark=StudyMarkRead.model_validate(mark), detail=_detail_for_study_mark(db, mark), due_now=_study_mark_due_now(mark)) for mark in page],
    )


@app.post("/study-review/{mark_id}/action", response_model=StudyMarkRead)
def apply_review_action_endpoint(mark_id: int, payload: ReviewActionRequest, db: Session = Depends(get_db)) -> StudyMarkRead:
    mark = get_study_mark(db, mark_id)
    if mark is None:
        raise HTTPException(status_code=404, detail="Study mark not found")
    return StudyMarkRead.model_validate(apply_review_action(db, mark, payload.action))


@app.post("/study-review/progress", response_model=StudyProgressResponse)
def read_study_progress(payload: StudyProgressRequest, db: Session = Depends(get_db)) -> StudyProgressResponse:
    marks = [_normalize_study_mark_defaults(mark) for mark in list_review_queue_marks(db, payload.mark_types, None)]
    if payload.statuses:
        marks = [mark for mark in marks if mark.status in payload.statuses]
    date_from, date_to, period_label = _resolve_progress_period(payload)
    if date_from:
        marks = [mark for mark in marks if (mark.last_reviewed_at or mark.created_at).date() >= date_from]
    if date_to:
        marks = [mark for mark in marks if (mark.last_reviewed_at or mark.created_at).date() <= date_to]
    events = list_study_review_events(db, [mark.id for mark in marks], date_from=date_from, date_to=date_to)
    return _build_study_progress_response(db, marks, events, period_label)


@app.post("/study-review/drills/recommendations", response_model=DrillRecommendationResponse)
def read_drill_recommendations(payload: DrillRecommendationRequest, db: Session = Depends(get_db)) -> DrillRecommendationResponse:
    return _build_drill_recommendations(payload, db)


@app.post("/study-review/drills/sessions", response_model=DrillSessionResponse)
def create_drill_session_endpoint(payload: DrillSessionCreateRequest, db: Session = Depends(get_db)) -> DrillSessionResponse:
    recommendations = _build_drill_recommendations(payload.recommendation_request, db)
    session_id = f"drill_{uuid.uuid4().hex[:16]}"
    session = create_drill_session(
        db,
        session_id,
        payload.recommendation_request.model_dump_json(),
        recommendations.items,
    )
    return _build_drill_session_response(db, session)


@app.get("/study-review/drills/sessions/{session_id}", response_model=DrillSessionResponse)
def read_drill_session(session_id: str, db: Session = Depends(get_db)) -> DrillSessionResponse:
    session = get_drill_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Drill session not found")
    return _build_drill_session_response(db, session)


@app.post("/study-review/drills/sessions/{session_id}/items/{item_id}/answer", response_model=DrillAnswerResponse)
def answer_drill_session_item(session_id: str, item_id: int, payload: DrillAnswerRequest, db: Session = Depends(get_db)) -> DrillAnswerResponse:
    session = get_drill_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Drill session not found")
    item = get_drill_session_item(db, session_id, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Drill session item not found")
    detail = _detail_for_drill_item(db, item)
    is_correct, expected_action, expected_amount, explanation = _grade_drill_answer(detail, payload.selected_action, payload.selected_amount)
    saved = save_drill_item_answer(db, session, item, payload.selected_action, payload.selected_amount, is_correct, 1.0 if is_correct else 0.0 if is_correct is False else None)
    refreshed_session = get_drill_session(db, session_id)
    return DrillAnswerResponse(
        item=_build_drill_session_item_read(db, saved),
        session=DrillSessionRead.model_validate(refreshed_session),
        is_correct=is_correct,
        expected_action=expected_action,
        expected_amount=expected_amount,
        explanation=explanation,
        summary=_build_drill_session_summary(list_drill_session_items(db, session_id)),
    )


@app.post("/study-review/drills/sessions/{session_id}/items/{item_id}/skip", response_model=DrillSessionResponse)
def skip_drill_item(session_id: str, item_id: int, db: Session = Depends(get_db)) -> DrillSessionResponse:
    session = get_drill_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Drill session not found")
    item = get_drill_session_item(db, session_id, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Drill session item not found")
    skip_drill_session_item(db, session, item)
    refreshed_session = get_drill_session(db, session_id)
    return _build_drill_session_response(db, refreshed_session)


def _build_drill_recommendations(payload: DrillRecommendationRequest, db: Session) -> DrillRecommendationResponse:
    marks = [_normalize_study_mark_defaults(mark) for mark in list_review_queue_marks(db, payload.mark_types, None)]
    if not payload.include_done:
        marks = [mark for mark in marks if mark.status != "done"]
    marks = [mark for mark in marks if mark.status != "archived"]
    date_from, date_to, period_label = _resolve_progress_period(payload)
    events = list_study_review_events(db, [mark.id for mark in marks], date_from=date_from, date_to=date_to)
    events_by_mark: Dict[int, List[object]] = {}
    for event in events:
        events_by_mark.setdefault(event.mark_id, []).append(event)

    detail_rows = []
    leak_groups: dict[str, dict[str, object]] = {}
    for mark in marks:
        try:
            detail = _detail_for_study_mark(db, mark)
        except HTTPException:
            continue
        street, action_line, range_profile = _study_context_labels(detail)
        if payload.streets and street not in payload.streets:
            continue
        if payload.action_lines and action_line not in payload.action_lines:
            continue
        if payload.range_profiles and range_profile not in payload.range_profiles:
            continue
        leak_key = f"{street}|{action_line}|{range_profile}"
        group = leak_groups.setdefault(
            leak_key,
            {
                "key": leak_key,
                "label": f"{street} / {action_line} / {range_profile}",
                "street": street,
                "action_line": action_line,
                "range_profile": range_profile,
                "marks": [],
            },
        )
        group["marks"].append(mark)
        detail_rows.append((mark, detail, street, action_line, range_profile, leak_key))

    leak_breakdown = _build_leak_breakdown(leak_groups)
    leak_bonus_keys = {item.key for item in leak_breakdown[:5]}
    recommendations = []
    reason_summary: Dict[str, int] = {}
    for mark, detail, street, action_line, range_profile, leak_key in detail_rows:
        item, reason_codes = _build_drill_recommendation_item(
            mark,
            detail,
            street,
            action_line,
            range_profile,
            events_by_mark.get(mark.id, []),
            leak_key in leak_bonus_keys,
        )
        recommendations.append(item)
        for code in reason_codes:
            reason_summary[code] = reason_summary.get(code, 0) + 1

    recommendations = sorted(recommendations, key=lambda item: (-item.priority_score, item.mark_id))
    return DrillRecommendationResponse(
        total_count=len(recommendations),
        period_label=period_label,
        limit=payload.limit,
        items=recommendations[: payload.limit],
        reason_summary=reason_summary,
    )


@app.post("/spot-packs/generate", response_model=SpotPackSummary)
def generate_spot_pack_endpoint(payload: SpotPackGenerateRequest, db: Session = Depends(get_db)) -> SpotPackSummary:
    try:
        payload = _apply_range_profile_config(payload, db)
        generated = generate_spot_pack(payload)
        pack = create_or_get_spot_pack(db, payload, generated)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return SpotPackSummary(
        pack=SpotPackRead.model_validate(pack),
        items=[SpotPackItemRead.model_validate(item) for item in list_spot_pack_items(db, pack.pack_id)],
    )


@app.post("/spot-packs/preview", response_model=SpotPackPreviewResponse)
def preview_spot_pack(payload: SpotPackGenerateRequest) -> SpotPackPreviewResponse:
    try:
        generated = generate_spot_pack(payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return _spot_pack_preview_from_generated(generated)


def _spot_pack_preview_from_generated(generated) -> SpotPackPreviewResponse:
    quality = summarize_generated_spots(generated)
    return SpotPackPreviewResponse(
        items=[
            SpotPackPreviewItem(
                spot_id=build_spot_id(item.situation),
                board_cards=item.situation.board_cards,
                hero_cards=item.situation.hero_cards,
                board_tags=item.board_tags,
                hero_tags=item.hero_tags,
                runout_tags=item.runout_tags,
                action_line_tags=item.action_line_tags,
                node_path=item.node_path,
                range_profile_id=item.range_profile_id,
                range_profile_name=item.range_profile_name,
                range_profile_tags=item.range_profile_tags,
                pot_size=item.situation.pot_size,
                current_bet=item.situation.current_bet,
                acting_position=_position_for_seat(item.situation, item.situation.player_to_act),
                situation=item.situation,
            )
            for item in generated[:50]
        ],
        quality=SpotPackQuality(**quality, batchable_count=quality["total_spots"]),
    )


@app.get("/spot-packs/templates", response_model=List[SpotPackTemplateRead])
def read_spot_pack_templates() -> List[SpotPackTemplateRead]:
    return [SpotPackTemplateRead.model_validate(template) for template in list_spot_pack_templates()]


@app.get("/spot-packs/action-line-templates", response_model=List[ActionLineTemplateRead])
def read_action_line_templates(street: str = None, position_family: str = None) -> List[ActionLineTemplateRead]:
    return [ActionLineTemplateRead.model_validate(template) for template in list_action_line_templates(street, position_family)]


@app.get("/spot-packs/range-profiles", response_model=List[RangeProfileRead])
def read_range_profiles(
    street: str = None,
    position_family: str = None,
    action_line_tag: str = None,
) -> List[RangeProfileRead]:
    return [
        RangeProfileRead.model_validate(profile)
        for profile in list_range_profiles(street=street, position_family=position_family, action_line_tag=action_line_tag)
    ]


@app.get("/knowledge-base/scopes", response_model=List[KnowledgeBaseScopeRead])
def read_knowledge_base_scopes() -> List[KnowledgeBaseScopeRead]:
    return [KnowledgeBaseScopeRead(scope_id=scope.scope_id, name=scope.name, description=scope.description, spot_pack_request=scope.spot_pack_request) for scope in list_kb_scopes()]


@app.get("/knowledge-base/seed/inventory")
def read_knowledge_base_seed_inventory(db: Session = Depends(get_db)) -> Dict[str, Any]:
    seed_config = load_seed_config(default_seed_config_path())
    generated = generate_seed_situations(seed_config)
    seed_solution_count = 0
    done_count = 0
    queued_count = 0
    failed_count = 0
    demo_count = 0
    real_count = 0
    build_count = 0
    build_planned_count = 0
    build_queued_count = 0
    build_done_count = 0
    build_real_count = 0
    build_demo_count = 0
    for solution in list_solution_records(db):
        try:
            analysis = DecisionAnalysis.model_validate_json(solution.analysis_json)
            metadata = analysis.metadata or {}
        except Exception:
            metadata = {}
        if metadata.get("seed_scope_id") != seed_config["scope_id"]:
            continue
        seed_solution_count += 1
        if solution.status == "done":
            done_count += 1
        elif solution.status == "queued":
            queued_count += 1
        elif solution.status == "failed":
            failed_count += 1
        if solution.ev_source == "demo" or metadata.get("ev_source") == "demo":
            demo_count += 1
        solver_config = get_solver_config_version(db, solution.config_id)
        if solver_config and is_real_solver_kind(solver_config.solver_kind):
            real_count += 1
    for build in list_knowledge_base_builds(db):
        try:
            coverage = json.loads(build.coverage_json or "{}")
        except json.JSONDecodeError:
            coverage = {}
        if coverage.get("seed_scope_id") != seed_config["scope_id"]:
            continue
        build_count += 1
        build_planned_count += build.planned_count
        if build.batch_id is not None:
            batch = get_batch_solve_job(db, build.batch_id)
            if batch is not None:
                build_queued_count += batch.queued_count
                build_done_count += batch.done_count
        if build.pack_id:
            solver_config = get_solver_config_version(db, build.config_id)
            for item in list_spot_pack_items(db, build.pack_id):
                solution = get_solution_record(db, build_solution_id(item.spot_id, build.config_id))
                if solution is None:
                    continue
                if solver_config and is_real_solver_kind(solver_config.solver_kind):
                    build_real_count += 1
                if solution.ev_source == "demo" or (solver_config and is_demo_solver_kind(solver_config.solver_kind)):
                    build_demo_count += 1
    return {
        "configs": [{"scope_id": seed_config["scope_id"], "name": seed_config["name"], "generated_spots": len(generated)}],
        "total_seed_solutions": seed_solution_count,
        "done_count": done_count,
        "queued_count": queued_count,
        "failed_count": failed_count,
        "demo_count": demo_count,
        "real_count": real_count,
        "build_count": build_count,
        "build_planned_count": build_planned_count,
        "build_queued_count": build_queued_count,
        "build_done_count": build_done_count,
        "build_real_count": build_real_count,
        "build_demo_count": build_demo_count,
    }


@app.post("/knowledge-base/seed/build")
def create_knowledge_base_seed_build(payload: Dict[str, Any], db: Session = Depends(get_db)) -> Dict[str, Any]:
    config_path = str(payload.get("config_path") or default_seed_config_path())
    config = load_seed_config(config_path)
    mode = str(payload.get("mode") or "build")
    if mode not in {"build", "run-build"}:
        raise HTTPException(status_code=400, detail="mode must be build or run-build")
    try:
        result = run_seed_pack(
            db,
            config,
            mode=mode,
            limit=int(payload["limit"]) if payload.get("limit") else None,
            run_items=int(payload.get("run_items") or 0),
            force_new_build=bool(payload.get("force_new_build") or False),
            config_id=payload.get("config_id"),
            solver_kind=payload.get("solver_kind"),
            solver_version=payload.get("solver_version"),
            strict_real=bool(payload.get("strict_real") or False),
            retry_failed=bool(payload.get("retry_failed") or False),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result.to_dict()


@app.post("/knowledge-base/builds", response_model=KnowledgeBaseBuildSummary)
def create_knowledge_base_build_endpoint(payload: KnowledgeBaseBuildCreate, db: Session = Depends(get_db)) -> KnowledgeBaseBuildSummary:
    scope = get_kb_scope(payload.scope_id)
    if scope is None:
        raise HTTPException(status_code=404, detail="Knowledge base scope not found")
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    if _scope_requires_healthy_primary(payload.scope_id):
        audit = _build_kb_primary_audit(db, record_event=False)
        if audit.status == "broken" and not payload.allow_broken_primary:
            _record_kb_event(
                db,
                "expansion_blocked",
                build_id=audit.primary_build_id,
                status="blocked",
                message="Expansion build creation blocked by broken primary audit.",
                metadata={"scope_id": payload.scope_id, "audit_status": audit.status, "checks": [check.model_dump(mode="json") for check in audit.checks]},
            )
            raise HTTPException(status_code=400, detail=f"Expansion blocked by primary audit: {audit.recommendation}")
    params = build_scope_spot_pack_request(scope, payload.config_id, payload.name)
    params = _apply_range_profile_config(params, db)
    generated = generate_spot_pack(params)
    pack = create_or_get_spot_pack(db, params, generated)
    items = list_spot_pack_items(db, pack.pack_id)
    batch = create_batch_solve_job(db, payload.name, [item.spot_id for item in items], pack.config_id, True)
    _requeue_archived_only_batch_items(db, batch.id)
    batch = get_batch_solve_job(db, batch.id)
    coverage = _calculate_kb_build_coverage(db, pack.pack_id, batch.id)
    build = create_knowledge_base_build(
        db,
        f"kb_{uuid.uuid4().hex[:16]}",
        scope.scope_id,
        payload.name,
        pack.config_id,
        pack.pack_id,
        batch.id,
        len(items),
        json.dumps(coverage, sort_keys=True, separators=(",", ":")),
    )
    _record_kb_event(
        db,
        "build_created",
        build_id=build.build_id,
        status="ok",
        message=f"Knowledge-base build created for scope {scope.scope_id}.",
        metadata={"scope_id": scope.scope_id, "config_id": pack.config_id, "planned_count": len(items)},
    )
    return _build_kb_summary(db, build)


@app.get("/knowledge-base/builds", response_model=List[KnowledgeBaseBuildSummary])
def read_knowledge_base_builds(db: Session = Depends(get_db)) -> List[KnowledgeBaseBuildSummary]:
    return [_build_kb_summary(db, build) for build in list_knowledge_base_builds(db)]


@app.get("/knowledge-base/inventory", response_model=KnowledgeBaseInventoryResponse)
def read_knowledge_base_inventory(db: Session = Depends(get_db)) -> KnowledgeBaseInventoryResponse:
    return _build_kb_inventory(db)


@app.get("/knowledge-base/primary-audit", response_model=KnowledgeBasePrimaryAuditResponse)
def read_knowledge_base_primary_audit(db: Session = Depends(get_db)) -> KnowledgeBasePrimaryAuditResponse:
    return _build_kb_primary_audit(db, record_event=True)


@app.get("/knowledge-base/events", response_model=List[KnowledgeBaseEventRead])
def read_knowledge_base_events(limit: int = 50, db: Session = Depends(get_db)) -> List[KnowledgeBaseEventRead]:
    return [KnowledgeBaseEventRead.model_validate(event) for event in list_knowledge_base_events(db, max(1, min(limit, 200)))]


@app.post("/knowledge-base/manual-action-events", response_model=KnowledgeBaseManualActionEventResponse)
def create_knowledge_base_manual_action_event(
    payload: KnowledgeBaseManualActionEventRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseManualActionEventResponse:
    event = _record_manual_action_event(db, payload)
    return KnowledgeBaseManualActionEventResponse(event=KnowledgeBaseEventRead.model_validate(event))


@app.get("/knowledge-base/manual-action-events", response_model=KnowledgeBaseManualActionEventHistoryResponse)
def read_knowledge_base_manual_action_events(
    limit: int = 50,
    actor: Optional[str] = None,
    action: Optional[str] = None,
    from_approval: Optional[str] = None,
    candidate_id: Optional[str] = None,
    build_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> KnowledgeBaseManualActionEventHistoryResponse:
    events = list_manual_action_events(
        db,
        limit=max(1, min(limit, 200)),
        actor=actor,
        action=action,
        from_approval=from_approval,
        candidate_id=candidate_id,
        build_id=build_id,
    )
    actor_counts: Dict[str, int] = {}
    action_counts: Dict[str, int] = {}
    for event in events:
        metadata = _event_metadata(event)
        event_actor = str(metadata.get("actor") or "unknown_operator")
        event_action = str(metadata.get("action") or event.event_type)
        actor_counts[event_actor] = actor_counts.get(event_actor, 0) + 1
        action_counts[event_action] = action_counts.get(event_action, 0) + 1
    return KnowledgeBaseManualActionEventHistoryResponse(
        events=[KnowledgeBaseEventRead.model_validate(event) for event in events],
        actor_counts=actor_counts,
        action_counts=action_counts,
        total_count=len(events),
    )


@app.get("/knowledge-base/coverage-gaps", response_model=KnowledgeBaseCoverageGapsResponse)
def read_knowledge_base_coverage_gaps(db: Session = Depends(get_db)) -> KnowledgeBaseCoverageGapsResponse:
    return _build_kb_coverage_gaps(db)


@app.get("/knowledge-base/next-expansions", response_model=KnowledgeBaseNextExpansionsResponse)
def read_knowledge_base_next_expansions(config_id: Optional[str] = None, db: Session = Depends(get_db)) -> KnowledgeBaseNextExpansionsResponse:
    return _build_kb_next_expansions(db, config_id)


@app.get("/knowledge-base/branches", response_model=KnowledgeBaseBranchesResponse)
def read_knowledge_base_branches(db: Session = Depends(get_db)) -> KnowledgeBaseBranchesResponse:
    return KnowledgeBaseBranchesResponse(branches=_list_kb_branches(db))


@app.get("/knowledge-base/branch-candidate-promotion-presets", response_model=KnowledgeBaseBranchCandidatePromotionPresetsResponse)
def read_knowledge_base_branch_candidate_promotion_presets() -> KnowledgeBaseBranchCandidatePromotionPresetsResponse:
    return KnowledgeBaseBranchCandidatePromotionPresetsResponse(
        presets=[
            KnowledgeBaseBranchCandidatePromotionPresetRead(
                preset_id=preset_id,
                label=str(value["label"]),
                description=str(value["description"]),
                overrides=KnowledgeBaseBranchCandidatePromotionOverrides.model_validate(value["overrides"]),
            )
            for preset_id, value in PROMOTION_PRESETS.items()
        ]
    )


@app.post("/knowledge-base/branch-match-preview", response_model=KnowledgeBaseBranchMatchPreviewResponse)
def preview_knowledge_base_branch_match(payload: RealAnswerRequest, db: Session = Depends(get_db)) -> KnowledgeBaseBranchMatchPreviewResponse:
    return _build_kb_branch_match_preview(db, payload)


@app.post("/knowledge-base/spot-route-decision", response_model=KnowledgeBaseSpotRouteDecisionResponse)
def decide_knowledge_base_spot_route(payload: RealAnswerRequest, db: Session = Depends(get_db)) -> KnowledgeBaseSpotRouteDecisionResponse:
    return _build_kb_spot_route_decision(db, payload)


@app.post("/knowledge-base/spot-route-action", response_model=KnowledgeBaseSpotRouteActionResponse)
def run_knowledge_base_spot_route_action(payload: KnowledgeBaseSpotRouteActionRequest, db: Session = Depends(get_db)) -> KnowledgeBaseSpotRouteActionResponse:
    return _run_kb_spot_route_action(db, payload)


@app.post("/knowledge-base/branch-candidates", response_model=KnowledgeBaseBranchCandidateCreateResponse)
def create_knowledge_base_branch_candidate(payload: KnowledgeBaseBranchCandidateCreateRequest, db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateCreateResponse:
    return _save_kb_branch_candidate(db, payload)


@app.get("/knowledge-base/branch-candidates", response_model=KnowledgeBaseBranchCandidateListResponse)
def read_knowledge_base_branch_candidates(db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateListResponse:
    return KnowledgeBaseBranchCandidateListResponse(candidates=[KnowledgeBaseBranchCandidateRead.model_validate(item) for item in list_branch_candidates(db)])


@app.post("/knowledge-base/branch-candidate-plan-queue", response_model=KnowledgeBaseCandidatePlanQueueResponse)
def read_knowledge_base_branch_candidate_plan_queue(
    payload: KnowledgeBaseCandidatePlanQueueRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseCandidatePlanQueueResponse:
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _build_kb_candidate_plan_queue(db, payload)


@app.post("/knowledge-base/branch-candidate-plan-queue/audit", response_model=KnowledgeBaseCandidatePlanQueueAuditResponse)
def audit_knowledge_base_branch_candidate_plan_queue(
    payload: KnowledgeBaseCandidatePlanQueueAuditRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseCandidatePlanQueueAuditResponse:
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _audit_kb_candidate_plan_queue(db, payload)


@app.get("/knowledge-base/branch-candidate-plan-queue/audit-approvals", response_model=KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse)
def read_knowledge_base_branch_candidate_plan_queue_audit_approvals(
    limit: int = 50,
    status: Optional[str] = None,
    intended_action: Optional[str] = None,
    active_only: bool = False,
    db: Session = Depends(get_db),
) -> KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse:
    approvals = list_candidate_audit_approvals(
        db,
        limit=max(1, min(limit, 200)),
        status=status,
        intended_action=intended_action,
        active_only=active_only,
    )
    rows = [KnowledgeBaseCandidatePlanQueueAuditApprovalRead.model_validate(approval) for approval in approvals]
    return KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse(
        approvals=rows,
        active_count=len([approval for approval in rows if approval.is_active]),
        used_count=len([approval for approval in rows if approval.is_used]),
        expired_count=len([approval for approval in rows if approval.is_expired]),
    )


@app.get("/knowledge-base/branch-candidate-plan-queue/audit-approvals/{token}", response_model=KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse)
def read_knowledge_base_branch_candidate_plan_queue_audit_approval_detail(
    token: str,
    db: Session = Depends(get_db),
) -> KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse:
    approval = get_candidate_audit_approval_by_token(db, token)
    if approval is None:
        raise HTTPException(status_code=404, detail="Audit approval not found")
    events = list_knowledge_base_events_for_audit_approval(db, approval.token, approval.id, 100)
    current_queue = _build_kb_candidate_plan_queue(
        db,
        KnowledgeBaseCandidatePlanQueueRequest(
            config_id=approval.config_id,
            include_promoted=bool(approval.include_promoted),
            include_rejected=bool(approval.include_rejected),
            limit=approval.limit,
        ),
    )
    return _build_candidate_audit_approval_detail(approval, events, current_queue)


@app.post("/knowledge-base/branch-candidate-plan-queue/bulk-action", response_model=KnowledgeBaseCandidatePlanQueueBulkActionResponse)
def run_knowledge_base_branch_candidate_plan_queue_bulk_action(
    payload: KnowledgeBaseCandidatePlanQueueBulkActionRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseCandidatePlanQueueBulkActionResponse:
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _run_kb_candidate_plan_queue_bulk_action(db, payload)


@app.get("/knowledge-base/branch-candidates/{candidate_id}", response_model=KnowledgeBaseBranchCandidateRead)
def read_knowledge_base_branch_candidate(candidate_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateRead:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    return KnowledgeBaseBranchCandidateRead.model_validate(candidate)


@app.patch("/knowledge-base/branch-candidates/{candidate_id}", response_model=KnowledgeBaseBranchCandidateRead)
def update_knowledge_base_branch_candidate(candidate_id: str, payload: KnowledgeBaseBranchCandidateUpdateRequest, db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateRead:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    updated = update_branch_candidate(
        db,
        candidate,
        status=payload.status,
        reason=payload.reason,
        priority=payload.priority,
        promoted_build_id=payload.promoted_build_id,
    )
    return KnowledgeBaseBranchCandidateRead.model_validate(updated)


@app.post("/knowledge-base/branch-candidates/{candidate_id}/promotion-plan", response_model=KnowledgeBaseBranchCandidateRead)
def save_knowledge_base_branch_candidate_promotion_plan(
    candidate_id: str,
    payload: KnowledgeBaseBranchCandidatePromotionPlanSaveRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseBranchCandidateRead:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    if payload.preset_id and payload.preset_id not in PROMOTION_PRESETS:
        raise HTTPException(status_code=422, detail=f"Unknown promotion preset: {payload.preset_id}")
    overrides = payload.overrides.model_dump(exclude_unset=True, exclude_none=True)
    overrides.pop("preset_id", None)
    updated = save_branch_candidate_promotion_plan(db, candidate, payload.preset_id, overrides, payload.notes)
    return KnowledgeBaseBranchCandidateRead.model_validate(updated)


@app.post("/knowledge-base/branch-candidates/{candidate_id}/promotion-preview", response_model=KnowledgeBaseBranchCandidatePromotionPreviewResponse)
def preview_knowledge_base_branch_candidate_promotion(
    candidate_id: str,
    payload: KnowledgeBaseBranchCandidatePromotionPreviewRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseBranchCandidatePromotionPreviewResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _build_kb_candidate_promotion_preview(db, candidate, payload.config_id, payload)


@app.get("/knowledge-base/branch-candidates/{candidate_id}/promotion-preset-recommendation", response_model=KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse)
def recommend_knowledge_base_branch_candidate_promotion_preset(
    candidate_id: str,
    config_id: str,
    db: Session = Depends(get_db),
) -> KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    if get_solver_config_version(db, config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _recommend_candidate_promotion_preset(db, candidate, config_id)


@app.post("/knowledge-base/branch-candidates/{candidate_id}/promote", response_model=KnowledgeBaseBranchCandidatePromotionResponse)
def promote_knowledge_base_branch_candidate(
    candidate_id: str,
    payload: KnowledgeBaseBranchCandidatePromoteRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseBranchCandidatePromotionResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    return _promote_kb_branch_candidate(db, candidate, payload)


@app.get("/knowledge-base/branch-candidates/{candidate_id}/build-status", response_model=KnowledgeBaseBranchCandidateBuildStatusResponse)
def read_knowledge_base_branch_candidate_build_status(candidate_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateBuildStatusResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    return _build_kb_candidate_build_status(db, candidate)


@app.post("/knowledge-base/branch-candidates/{candidate_id}/build-run", response_model=KnowledgeBaseBranchCandidateBuildStatusResponse)
def run_knowledge_base_branch_candidate_build(
    candidate_id: str,
    payload: KnowledgeBaseBranchCandidateBuildRunRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseBranchCandidateBuildStatusResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    build = get_knowledge_base_build(db, candidate.promoted_build_id) if candidate.promoted_build_id else None
    if build is None:
        raise HTTPException(status_code=400, detail="Branch candidate is not promoted")
    run_payload = _candidate_build_run_payload(payload)
    run_knowledge_base_build(build.build_id, run_payload, db)
    refreshed_candidate = get_branch_candidate(db, candidate_id) or candidate
    return _build_kb_candidate_build_status(db, refreshed_candidate)


@app.get("/knowledge-base/branch-candidates/{candidate_id}/failures", response_model=KnowledgeBaseBranchCandidateFailuresResponse)
def read_knowledge_base_branch_candidate_failures(candidate_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateFailuresResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    build = _candidate_promoted_build_or_400(db, candidate)
    return _build_candidate_failures_response(db, candidate, build)


@app.post("/knowledge-base/branch-candidates/{candidate_id}/retry-failed", response_model=KnowledgeBaseBranchCandidateBuildStatusResponse)
def retry_knowledge_base_branch_candidate_failures(
    candidate_id: str,
    payload: KnowledgeBaseBranchCandidateRetryFailedRequest,
    db: Session = Depends(get_db),
) -> KnowledgeBaseBranchCandidateBuildStatusResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    build = _candidate_promoted_build_or_400(db, candidate)
    if build.batch_id is None:
        raise HTTPException(status_code=400, detail="Candidate build has no batch")
    batch = get_batch_solve_job(db, build.batch_id)
    if batch is None:
        raise HTTPException(status_code=400, detail="Candidate build batch not found")
    retry_failed_batch_items(db, batch)
    if payload.run_after_retry:
        run_knowledge_base_build(
            build.build_id,
            KnowledgeBaseBuildRunRequest(max_items=payload.max_items, retry_failed=True, stop_on_error=False),
            db,
        )
    refreshed_candidate = get_branch_candidate(db, candidate_id) or candidate
    return _build_kb_candidate_build_status(db, refreshed_candidate)


@app.get("/knowledge-base/branch-candidates/{candidate_id}/activation-decision", response_model=KnowledgeBaseBranchCandidateBuildStatusResponse)
def read_knowledge_base_branch_candidate_activation_decision(candidate_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBranchCandidateBuildStatusResponse:
    candidate = get_branch_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Branch candidate not found")
    return _build_kb_candidate_build_status(db, candidate, include_activation=True)


@app.post("/knowledge-base/expansion-preview", response_model=KnowledgeBaseExpansionPreviewResponse)
def preview_knowledge_base_expansion(payload: KnowledgeBaseExpansionPreviewRequest, db: Session = Depends(get_db)) -> KnowledgeBaseExpansionPreviewResponse:
    scope = get_kb_scope(payload.scope_id)
    if scope is None:
        raise HTTPException(status_code=404, detail="Knowledge base scope not found")
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")
    params = build_scope_spot_pack_request(scope, payload.config_id, payload.name)
    params = _apply_range_profile_config(params, db)
    generated = generate_spot_pack(params)
    return _build_kb_expansion_preview(db, payload.scope_id, payload.config_id, generated)


@app.get("/knowledge-base/builds/{build_id}", response_model=KnowledgeBaseBuildSummary)
def read_knowledge_base_build(build_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBuildSummary:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    return _build_kb_summary(db, build)


@app.get("/knowledge-base/builds/{build_id}/compare", response_model=KnowledgeBaseBuildCompareResponse)
def compare_knowledge_base_build(build_id: str, other_build_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBuildCompareResponse:
    build = get_knowledge_base_build(db, build_id)
    other = get_knowledge_base_build(db, other_build_id)
    if build is None or other is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    return _compare_kb_builds(db, build, other)


@app.get("/knowledge-base/builds/{build_id}/activation-decision", response_model=KnowledgeBaseActivationDecisionResponse)
def read_knowledge_base_activation_decision(build_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseActivationDecisionResponse:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    return _build_kb_activation_decision(db, build)


@app.get("/knowledge-base/builds/{build_id}/readiness", response_model=KnowledgeBaseReadinessResponse)
def read_knowledge_base_build_readiness(build_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseReadinessResponse:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    return _build_kb_readiness(db, build)


@app.post("/knowledge-base/builds/{build_id}/run", response_model=KnowledgeBaseBuildSummary)
def run_knowledge_base_build(build_id: str, payload: KnowledgeBaseBuildRunRequest, db: Session = Depends(get_db)) -> KnowledgeBaseBuildSummary:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    if build.batch_id is None:
        raise HTTPException(status_code=400, detail="Knowledge base build has no batch")
    is_smoke = _is_kb_smoke_run(payload)
    is_chunk = _is_kb_controlled_chunk_run(payload)
    before_coverage = _calculate_kb_build_coverage(db, build.pack_id, build.batch_id)
    if is_smoke:
        _record_kb_event(
            db,
            "expansion_smoke_started",
            build_id=build.build_id,
            status="running",
            message=f"Smoke run started for {build.scope_id}.",
            metadata={
                "scope_id": build.scope_id,
                "batch_id": build.batch_id,
                "max_items": payload.max_items,
                "solved_before": int(before_coverage.get("solved_count", 0)),
                "failed_before": int(before_coverage.get("failed_count", 0)),
            },
        )
    elif is_chunk:
        _record_kb_chunk_started_event(db, build, payload, before_coverage)
    update_knowledge_base_build(db, build, status="running")
    batch = run_batch_solve(db, build.batch_id, BatchSolveRunRequest(max_items=payload.max_items, retry_failed=payload.retry_failed, stop_on_error=payload.stop_on_error))
    refreshed = get_knowledge_base_build(db, build_id)
    coverage = _calculate_kb_build_coverage(db, refreshed.pack_id, batch.id)
    status = _kb_build_status_from_batch(batch)
    updated = update_knowledge_base_build(
        db,
        refreshed,
        status=status,
        solved_count=int(coverage.get("solved_count", 0)),
        failed_count=int(coverage.get("failed_count", 0)),
        coverage_json=json.dumps(coverage, sort_keys=True, separators=(",", ":")),
    )
    if is_smoke:
        _record_kb_smoke_result_event(db, updated, before_coverage, coverage)
    elif is_chunk:
        _record_kb_chunk_result_event(db, updated, payload, before_coverage, coverage)
    return _build_kb_summary(db, updated)


@app.post("/knowledge-base/builds/{build_id}/archive", response_model=KnowledgeBaseBuildSummary)
def archive_knowledge_base_build(
    build_id: str,
    payload: KnowledgeBaseBuildArchiveRequest = KnowledgeBaseBuildArchiveRequest(),
    db: Session = Depends(get_db),
) -> KnowledgeBaseBuildSummary:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    summary = _build_kb_summary(db, build)
    inventory = _build_kb_inventory(db)
    active_ids = [item for item in inventory.active_build_ids if item != build_id]
    if summary.build.is_archived:
        return summary
    if _kb_usage_status(summary, get_solver_config_version(db, summary.build.config_id), _ev_source_distribution_for_build(db, summary.build.pack_id, summary.build.config_id)) == "active" and not active_ids and not payload.force:
        raise HTTPException(status_code=400, detail="Cannot archive the only active knowledge-base build without force=true")
    archived = update_knowledge_base_build(db, build, is_archived=1, archived_at=datetime.utcnow())
    return _build_kb_summary(db, archived)


@app.post("/knowledge-base/builds/{build_id}/restore", response_model=KnowledgeBaseBuildSummary)
def restore_knowledge_base_build(build_id: str, db: Session = Depends(get_db)) -> KnowledgeBaseBuildSummary:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    restored = update_knowledge_base_build(db, build, is_archived=0, archived_at=None)
    return _build_kb_summary(db, restored)


@app.post("/knowledge-base/builds/{build_id}/activate", response_model=KnowledgeBaseInventoryResponse)
def activate_knowledge_base_build(
    build_id: str,
    payload: KnowledgeBaseBuildActivateRequest = KnowledgeBaseBuildActivateRequest(),
    db: Session = Depends(get_db),
) -> KnowledgeBaseInventoryResponse:
    build = get_knowledge_base_build(db, build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Knowledge base build not found")
    if build.is_archived:
        raise HTTPException(status_code=400, detail="Archived knowledge-base build cannot be primary")
    readiness = _build_kb_readiness(db, build)
    if not readiness.can_activate:
        raise HTTPException(status_code=400, detail=f"Build is not ready for activation: {readiness.recommendation}")
    decision = _build_kb_activation_decision(db, build)
    if decision.decision == "keep_as_active_branch" and not payload.force_cross_branch_activation:
        raise HTTPException(status_code=400, detail=f"Build should remain an active branch, not replace primary: {decision.reason}")
    if decision.decision in {"pause_and_debug", "not_ready"}:
        raise HTTPException(status_code=400, detail=f"Build cannot be activated: {decision.reason}")
    previous_primary = [item for item in list_knowledge_base_builds(db) if item.is_primary and item.build_id != build_id]
    if previous_primary and not payload.deactivate_previous:
        raise HTTPException(status_code=400, detail="A primary build already exists")
    previous_primary_id = previous_primary[0].build_id if previous_primary else None
    now = datetime.utcnow()
    for previous in previous_primary:
        update_knowledge_base_build(
            db,
            previous,
            is_primary=0,
            primary_at=None,
            activated_from_build_id=None,
            is_archived=1 if payload.archive_previous else None,
            archived_at=now if payload.archive_previous else None,
        )
    activated = get_knowledge_base_build(db, build_id)
    update_knowledge_base_build(
        db,
        activated,
        is_primary=1,
        primary_at=now,
        activated_from_build_id=previous_primary_id,
    )
    _record_kb_event(
        db,
        "primary_activated",
        build_id=build_id,
        related_build_id=previous_primary_id,
        status="ok",
        message=f"Primary build activated: {build_id}.",
        metadata={"archive_previous": payload.archive_previous, "force_cross_branch_activation": payload.force_cross_branch_activation, "activation_decision": decision.decision},
    )
    return _build_kb_inventory(db)


@app.post("/knowledge-base/primary/rollback", response_model=KnowledgeBaseInventoryResponse)
def rollback_knowledge_base_primary(
    payload: KnowledgeBaseRollbackRequest = KnowledgeBaseRollbackRequest(),
    db: Session = Depends(get_db),
) -> KnowledgeBaseInventoryResponse:
    primary_rows = [build for build in list_knowledge_base_builds(db) if build.is_primary]
    if len(primary_rows) != 1:
        raise HTTPException(status_code=400, detail=f"Rollback requires exactly one primary build, found {len(primary_rows)}")
    current = primary_rows[0]
    previous_id = current.activated_from_build_id
    if not previous_id:
        raise HTTPException(status_code=400, detail="Current primary has no previous primary to roll back to")
    previous = get_knowledge_base_build(db, previous_id)
    if previous is None:
        raise HTTPException(status_code=404, detail="Previous primary build not found")
    if previous.is_archived:
        raise HTTPException(status_code=400, detail="Previous primary is archived and cannot be restored as primary")
    readiness = _build_kb_readiness(db, previous)
    if not readiness.can_activate:
        raise HTTPException(status_code=400, detail=f"Previous primary is not ready for activation: {readiness.recommendation}")
    now = datetime.utcnow()
    update_knowledge_base_build(db, current, is_primary=0, primary_at=None, activated_from_build_id=None)
    update_knowledge_base_build(db, previous, is_primary=1, primary_at=now, activated_from_build_id=current.build_id)
    _record_kb_event(
        db,
        "primary_rollback",
        build_id=previous.build_id,
        related_build_id=current.build_id,
        status="ok",
        message=payload.reason,
        metadata={"from_build_id": current.build_id, "to_build_id": previous.build_id},
    )
    return _build_kb_inventory(db)


@app.post("/spot-packs/generate-from-template", response_model=SpotPackSummary)
def generate_spot_pack_from_template(payload: SpotPackGenerateFromTemplateRequest, db: Session = Depends(get_db)) -> SpotPackSummary:
    try:
        template = get_spot_pack_template(payload.template_id)
        params = SpotPackGenerateRequest(
            **{
                key: value
                for key, value in template.items()
                if key
                in {
                    "position_family",
                    "street",
                    "stack_bb",
                    "pot_bb",
                    "board_textures",
                    "hero_buckets",
                    "runout_textures",
                    "max_boards",
                    "max_runouts_per_board",
                    "hands_per_board",
                    "action_line_template_id",
                    "action_line_tags",
                    "range_profile_id",
                    "description",
                }
            },
            name=payload.name or str(template["name"]),
            config_id=payload.config_id,
        )
        params = _apply_range_profile_config(params, db)
        generated = generate_spot_pack(params)
        pack = create_or_get_spot_pack(db, params, generated)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return SpotPackSummary(
        pack=SpotPackRead.model_validate(pack),
        items=[SpotPackItemRead.model_validate(item) for item in list_spot_pack_items(db, pack.pack_id)],
    )


@app.get("/spot-packs", response_model=List[SpotPackRead])
def read_spot_packs(db: Session = Depends(get_db)) -> List[SpotPackRead]:
    return [SpotPackRead.model_validate(row) for row in list_spot_packs(db)]


@app.get("/spot-packs/{pack_id}/items", response_model=List[SpotPackItemRead])
def read_spot_pack_items(
    pack_id: str,
    limit: int = 50,
    offset: int = 0,
    board_tag: str = None,
    hero_tag: str = None,
    runout_tag: str = None,
    range_profile_id: str = None,
    street: str = None,
    db: Session = Depends(get_db),
) -> List[SpotPackItemRead]:
    if get_spot_pack(db, pack_id) is None:
        raise HTTPException(status_code=404, detail="Spot pack not found")
    items = [
        item
        for item in list_spot_pack_items(db, pack_id)
        if _spot_pack_item_matches_filters(
            item,
            [board_tag] if board_tag else [],
            [hero_tag] if hero_tag else [],
            [runout_tag] if runout_tag else [],
            [],
            [range_profile_id] if range_profile_id else [],
            street,
            None,
        )
    ]
    safe_limit = max(min(limit, 200), 1)
    safe_offset = max(offset, 0)
    return [SpotPackItemRead.model_validate(item) for item in items[safe_offset : safe_offset + safe_limit]]


@app.get("/spot-packs/{pack_id}", response_model=SpotPackSummary)
def read_spot_pack(pack_id: str, db: Session = Depends(get_db)) -> SpotPackSummary:
    pack = get_spot_pack(db, pack_id)
    if pack is None:
        raise HTTPException(status_code=404, detail="Spot pack not found")
    return SpotPackSummary(
        pack=SpotPackRead.model_validate(pack),
        items=[SpotPackItemRead.model_validate(item) for item in list_spot_pack_items(db, pack_id)],
    )


@app.post("/spot-packs/{pack_id}/create-batch", response_model=BatchSolveRead)
def create_batch_from_spot_pack(
    pack_id: str,
    payload: SpotPackCreateBatchRequest,
    db: Session = Depends(get_db),
) -> BatchSolveRead:
    pack = get_spot_pack(db, pack_id)
    if pack is None:
        raise HTTPException(status_code=404, detail="Spot pack not found")
    items = [
        item
        for item in list_spot_pack_items(db, pack_id)
        if _spot_pack_item_matches_filters(
            item,
            payload.include_board_tags,
            payload.include_hero_tags,
            payload.include_runout_tags,
            payload.include_action_line_tags,
            payload.include_range_profile_ids,
            payload.street,
            payload.node_path,
        )
    ]
    if not items:
        raise HTTPException(status_code=404, detail="Spot pack has no items")
    config_id = payload.config_id or pack.config_id
    batch_name = payload.name or f"{pack.name} batch"
    try:
        batch = create_batch_solve_job(
            db,
            batch_name,
            [item.spot_id for item in items],
            config_id,
            payload.skip_existing,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BatchSolveRead.model_validate(batch)


@app.get("/spot-packs/{pack_id}/quality", response_model=SpotPackQuality)
def read_spot_pack_quality(pack_id: str, db: Session = Depends(get_db)) -> SpotPackQuality:
    pack = get_spot_pack(db, pack_id)
    if pack is None:
        raise HTTPException(status_code=404, detail="Spot pack not found")
    items = list_spot_pack_items(db, pack_id)
    board_distribution: dict[str, int] = {}
    hero_distribution: dict[str, int] = {}
    runout_distribution: dict[str, int] = {}
    street_distribution: dict[str, int] = {}
    action_line_distribution: dict[str, int] = {}
    node_path_distribution: dict[str, int] = {}
    range_profile_distribution: dict[str, int] = {}
    boards = set()
    hero_hands = set()
    solved_count = 0
    warnings: list[str] = []
    for item in items:
        boards.add(item.board_cards_json)
        hero_hands.add(item.hero_cards_json)
        tags = json.loads(item.tags_json)
        for tag in tags.get("board", []):
            board_distribution[tag] = board_distribution.get(tag, 0) + 1
        for tag in tags.get("hero", []):
            hero_distribution[tag] = hero_distribution.get(tag, 0) + 1
        for tag in tags.get("runout", []):
            runout_distribution[tag] = runout_distribution.get(tag, 0) + 1
        street = tags.get("street", pack.street)
        street_distribution[street] = street_distribution.get(street, 0) + 1
        for tag in tags.get("action_line", []):
            action_line_distribution[tag] = action_line_distribution.get(tag, 0) + 1
        node_path = tags.get("node_path")
        if node_path:
            node_path_distribution[node_path] = node_path_distribution.get(node_path, 0) + 1
        range_profile = tags.get("range_profile")
        if range_profile:
            range_profile_distribution[range_profile] = range_profile_distribution.get(range_profile, 0) + 1
        if get_solution_record(db, build_solution_id(item.spot_id, pack.config_id)):
            solved_count += 1
    if not items:
        warnings.append("Spot pack has no items.")
    return SpotPackQuality(
        total_spots=len(items),
        unique_boards=len(boards),
        unique_hero_hands=len(hero_hands),
        board_tag_distribution=board_distribution,
        hero_tag_distribution=hero_distribution,
        runout_tag_distribution=runout_distribution,
        street_distribution=street_distribution,
        action_line_distribution=action_line_distribution,
        node_path_distribution=node_path_distribution,
        range_profile_distribution=range_profile_distribution,
        turn_count=street_distribution.get("turn", 0),
        river_count=street_distribution.get("river", 0),
        solved_count=solved_count,
        batchable_count=max(len(items) - solved_count, 0),
        warnings=warnings,
    )


def _spot_pack_item_matches_filters(
    item,
    board_tags: List[str],
    hero_tags: List[str],
    runout_tags: List[str] = None,
    action_line_tags: List[str] = None,
    range_profile_ids: List[str] = None,
    street: str = None,
    node_path: str = None,
) -> bool:
    tags = json.loads(item.tags_json)
    if board_tags and not set(board_tags).intersection(tags.get("board", [])):
        return False
    if hero_tags and not set(hero_tags).intersection(tags.get("hero", [])):
        return False
    if runout_tags and not set(runout_tags).intersection(tags.get("runout", [])):
        return False
    if action_line_tags and not set(action_line_tags).intersection(tags.get("action_line", [])):
        return False
    if range_profile_ids and tags.get("range_profile") not in range_profile_ids:
        return False
    if street and tags.get("street") != street:
        return False
    if node_path and tags.get("node_path") != node_path:
        return False
    return True


def _apply_range_profile_config(payload: SpotPackGenerateRequest, db: Session) -> SpotPackGenerateRequest:
    profile = get_range_profile(payload.range_profile_id)
    if payload.range_profile_id and profile is None:
        raise ValueError(f"Range profile not found: {payload.range_profile_id}")
    if profile is None:
        return payload

    base_config = get_solver_config_version(db, payload.config_id)
    if base_config is None:
        raise ValueError(f"Solver config not found: {payload.config_id}")
    base_settings = SolverSettings.model_validate_json(base_config.settings_json)
    profiled_settings = SolverSettings(
        **{
            **base_settings.model_dump(mode="json"),
            "ip_range": profile.ip_range,
            "oop_range": profile.oop_range,
        }
    )
    profiled_config = create_or_get_solver_config_version(
        db,
        profiled_settings,
        f"{base_config.name} / {profile.name}",
        base_config.solver_kind,
        base_config.solver_version,
    )
    return payload.model_copy(update={"config_id": profiled_config.config_id})


def _position_for_seat(situation: PokerSituation, seat: int) -> str:
    for player in situation.players:
        if player.seat == seat:
            return player.position or f"seat-{seat}"
    return f"seat-{seat}"


def _library_tags_match(tags: dict[str, object], payload: SolutionLibrarySearchRequest) -> bool:
    if payload.board_tags and not set(payload.board_tags).intersection(tags.get("board", [])):
        return False
    if payload.hero_tags and not set(payload.hero_tags).intersection(tags.get("hero", [])):
        return False
    if payload.runout_tags and not set(payload.runout_tags).intersection(tags.get("runout", [])):
        return False
    if payload.action_line_tags and not set(payload.action_line_tags).intersection(tags.get("action_line", [])):
        return False
    if payload.node_path and tags.get("node_path") != payload.node_path:
        return False
    if payload.range_profile_ids and tags.get("range_profile") not in payload.range_profile_ids:
        return False
    if payload.street and tags.get("street") != payload.street:
        return False
    return True


def _library_status_matches(status: str, solution, solved_status: str) -> bool:
    if solved_status == "all":
        return True
    if solved_status == "solved":
        return solution is not None and solution.status == "done"
    if solved_status == "failed":
        return solution is not None and solution.status == "failed"
    if solved_status == "unsolved":
        return solution is None or solution.status != "done"
    return True


def _latest_batch_item_status(db: Session, spot_id: str, solution_id: str) -> str:
    status = "unsolved"
    latest_id = -1
    for batch in list_batch_solve_jobs(db):
        for item in list_batch_solve_items(db, batch.id):
            if item.spot_id == spot_id and item.solution_id == solution_id and item.id > latest_id:
                status = item.status
                latest_id = item.id
    return status


def _build_solution_search_item(pack, pack_item, tags: dict[str, object], spot, solution, status: str) -> SolutionLibrarySearchItem:
    analysis = DecisionAnalysis.model_validate(json.loads(solution.analysis_json)) if solution is not None and solution.analysis_json else None
    top_actions = sorted(analysis.action_evaluations, key=lambda action: action.ev_bb, reverse=True)[:3] if analysis else []
    return SolutionLibrarySearchItem(
        spot_id=pack_item.spot_id,
        solution_id=solution.solution_id if solution else None,
        pack_id=pack.pack_id,
        pack_name=pack.name,
        config_id=pack.config_id,
        status=status,
        street=tags.get("street", pack.street),
        position_family=pack.position_family,
        board_cards=json.loads(pack_item.board_cards_json),
        hero_cards=json.loads(pack_item.hero_cards_json),
        tags=tags,
        node_path=tags.get("node_path") or (solution.node_path if solution else None),
        range_profile=tags.get("range_profile") or None,
        range_profile_name=tags.get("range_profile_name") or None,
        recommended_action=analysis.recommended_action.label if analysis else None,
        recommended_frequency_percent=analysis.recommended_action.frequency_percent if analysis else None,
        best_ev_bb=top_actions[0].ev_bb if top_actions else None,
        top_actions=top_actions,
        confidence=analysis.confidence if analysis else None,
        ev_source=solution.ev_source if solution else None,
        quality_status=solution.quality_status if solution else None,
        solver_kind=pack_config.solver_kind if (pack_config := get_solver_config_version(object_session(pack), pack.config_id)) else None,
        is_real_solver=is_real_solver_kind(pack_config.solver_kind if pack_config else None),
        is_demo_solver=is_demo_solver_kind(pack_config.solver_kind if pack_config else None),
        created_at=pack_item.created_at,
        updated_at=solution.updated_at if solution else None,
    )


def _solver_answer_fields(config=None, solution=None) -> Dict[str, object]:
    solver_kind = config.solver_kind if config is not None else None
    return {
        "solver_kind": solver_kind,
        "is_real_solver": is_real_solver_kind(solver_kind),
        "is_demo_solver": is_demo_solver_kind(solver_kind),
        "quality_status": solution.quality_status if solution is not None else None,
        "ev_source": solution.ev_source if solution is not None else None,
    }


def _best_ready_solution_for_spot(db: Session, spot_id: str, requested_config, ignored_solution_ids: Optional[set[str]] = None) -> Optional[object]:
    ignored_solution_ids = ignored_solution_ids or set()
    primary_solution_ids = _primary_solution_ids(db)
    candidates = []
    for solution in list_solution_records(db):
        if solution.spot_id != spot_id or solution.status != "done":
            continue
        if solution.solution_id in ignored_solution_ids:
            continue
        config = get_solver_config_version(db, solution.config_id)
        if config is None:
            continue
        if config.settings_json != requested_config.settings_json:
            continue
        candidates.append((solution, config))
    if not candidates:
        return None
    candidates.sort(key=lambda item: _solution_priority(item[0], item[1], requested_config.config_id, primary_solution_ids))
    return candidates[0][0]


def _solution_priority(solution, config, requested_config_id: str, primary_solution_ids: Optional[set[str]] = None) -> tuple:
    primary_solution_ids = primary_solution_ids or set()
    return (
        0 if solution.solution_id in primary_solution_ids else 1,
        0 if is_real_solver_kind(config.solver_kind) else 1,
        _quality_priority(solution.quality_status),
        _ev_source_priority(solution.ev_source),
        0 if config.config_id == requested_config_id else 1,
        -solution.updated_at.timestamp() if solution.updated_at else 0,
    )


def _quality_priority(quality_status: Optional[str]) -> int:
    return {
        "validated": 0,
        "ok": 0,
        "warning": 1,
        None: 2,
        "unknown": 2,
        "unsupported": 3,
        "failed": 4,
    }.get(quality_status, 3)


def _ev_source_priority(ev_source: Optional[str]) -> int:
    if ev_source == "texas_solver_action_evs":
        return 0
    if ev_source and ev_source not in {"not_available", "unknown"}:
        return 1
    if ev_source == "not_available":
        return 2
    return 3


def _build_solution_detail_response(db: Session, spot, config, solution) -> SolutionDetailResponse:
    situation = PokerSituation.model_validate(json.loads(spot.situation_json))
    settings = SolverSettings.model_validate_json(config.settings_json)
    analysis = DecisionAnalysis.model_validate(json.loads(solution.analysis_json)) if solution is not None and solution.analysis_json else None
    pack_context = _resolve_pack_context(db, spot.spot_id, config.config_id)
    tags = pack_context.tags if pack_context else {}
    solution_id = build_solution_id(spot.spot_id, config.config_id)
    status = solution.status if solution is not None else _latest_batch_item_status(db, spot.spot_id, solution_id)
    return SolutionDetailResponse(
        spot=SpotDefinitionRead.model_validate(spot),
        config=SolverConfigRead.model_validate(config),
        solution=SolutionRecordRead.model_validate(solution) if solution else None,
        analysis=analysis,
        situation=situation,
        settings=settings,
        pack_context=pack_context,
        status=status,
        action_evaluations=analysis.action_evaluations if analysis else [],
        recommended_action=analysis.recommended_action if analysis else None,
        quality_status=solution.quality_status if solution else None,
        ev_source=solution.ev_source if solution else None,
        solver_kind=config.solver_kind if config else None,
        is_real_solver=is_real_solver_kind(config.solver_kind if config else None),
        is_demo_solver=is_demo_solver_kind(config.solver_kind if config else None),
        node_path=tags.get("node_path") or (solution.node_path if solution else None),
        range_profile=tags.get("range_profile") or None,
        range_profile_name=tags.get("range_profile_name") or None,
        run_dir=solution.run_dir if solution else None,
    )


def _resolve_pack_context(db: Session, spot_id: str, config_id: str) -> Optional[SolutionPackContext]:
    for pack in list_spot_packs(db):
        if pack.config_id != config_id:
            continue
        for item in list_spot_pack_items(db, pack.pack_id):
            if item.spot_id == spot_id:
                return SolutionPackContext(
                    pack_id=pack.pack_id,
                    pack_name=pack.name,
                    tags=json.loads(item.tags_json),
                    board_cards=json.loads(item.board_cards_json),
                    hero_cards=json.loads(item.hero_cards_json),
                )
    return None


def _build_comparison_side(db: Session, spot_id: str, config, solution) -> SolutionComparisonSide:
    analysis = DecisionAnalysis.model_validate(json.loads(solution.analysis_json)) if solution is not None and solution.analysis_json else None
    status = solution.status if solution is not None else _latest_batch_item_status(db, spot_id, build_solution_id(spot_id, config.config_id))
    return SolutionComparisonSide(
        config_id=config.config_id,
        config_name=config.name,
        status=status,
        recommended_action=analysis.recommended_action if analysis else None,
        action_evaluations=analysis.action_evaluations if analysis else [],
        quality_status=solution.quality_status if solution else None,
        ev_source=solution.ev_source if solution else None,
    )


def _action_key(action: ActionEvaluation) -> str:
    return f"{action.action_type.value}:{round(float(action.amount), 4)}"


def _build_action_deltas(base_actions: List[ActionEvaluation], compare_actions: List[ActionEvaluation]) -> List[ActionDelta]:
    base_by_key = {_action_key(action): action for action in base_actions}
    compare_by_key = {_action_key(action): action for action in compare_actions}
    deltas: list[ActionDelta] = []
    for key in sorted(set(base_by_key) | set(compare_by_key)):
        base = base_by_key.get(key)
        compare = compare_by_key.get(key)
        base_ev = base.ev_bb if base else None
        compare_ev = compare.ev_bb if compare else None
        base_freq = base.frequency_percent if base else None
        compare_freq = compare.frequency_percent if compare else None
        deltas.append(
            ActionDelta(
                action_key=key,
                label=(base or compare).label,
                base_ev_bb=base_ev,
                compare_ev_bb=compare_ev,
                delta_ev_bb=round(compare_ev - base_ev, 4) if base_ev is not None and compare_ev is not None else None,
                base_frequency_percent=base_freq,
                compare_frequency_percent=compare_freq,
                delta_frequency_percent=round(compare_freq - base_freq, 4) if base_freq is not None and compare_freq is not None else None,
            )
        )
    return deltas


def _comparison_summary(base: SolutionComparisonSide, compare: SolutionComparisonSide, deltas: List[ActionDelta]) -> str:
    if base.status != "done" and compare.status != "done":
        return "Both configs are unsolved for this spot."
    if base.status != "done":
        return "Base config is unsolved for this spot."
    if compare.status != "done":
        return "Compare config is unsolved for this spot."
    if not deltas:
        return "Both configs are solved, but no comparable action evaluations were found."
    biggest = max((delta for delta in deltas if delta.delta_ev_bb is not None), key=lambda item: abs(item.delta_ev_bb), default=None)
    if biggest is None:
        return "Both configs are solved, but actions do not overlap."
    return f"Largest EV delta: {biggest.label} {biggest.delta_ev_bb:+.2f}bb."


def _normalize_study_mark_defaults(mark):
    changed = False
    if not getattr(mark, "status", None):
        mark.status = "open"
        changed = True
    if getattr(mark, "review_count", None) is None:
        mark.review_count = 0
        changed = True
    if changed:
        mark.updated_at = mark.updated_at or mark.created_at
    return mark


def _study_mark_due_now(mark) -> bool:
    if mark.status == "archived":
        return False
    if mark.next_review_at is None:
        return mark.status == "open"
    return mark.next_review_at <= datetime.utcnow()


def _review_queue_sort_key(mark) -> tuple:
    priority = {"mistake": 0, "hard": 1, "review": 2, "favorite": 3}
    return (
        0 if _study_mark_due_now(mark) else 1,
        priority.get(mark.mark_type, 9),
        mark.updated_at or mark.created_at,
    )


def _detail_for_study_mark(db: Session, mark) -> SolutionDetailResponse:
    spot = get_spot_definition(db, mark.spot_id)
    config = get_solver_config_version(db, mark.config_id)
    if spot is None:
        raise HTTPException(status_code=404, detail=f"Spot not found: {mark.spot_id}")
    if config is None:
        raise HTTPException(status_code=404, detail=f"Solver config not found: {mark.config_id}")
    solution = get_solution_record(db, build_solution_id(mark.spot_id, mark.config_id))
    return _build_solution_detail_response(db, spot, config, solution)


def _real_answer_unsupported_reason(situation: PokerSituation) -> Optional[str]:
    active_players = [player for player in situation.players if player.is_active]
    if len(active_players) != 2:
        return "Phase 31 supports heads-up NLHE spots with exactly 2 active players."
    if len(situation.hero_cards) != 2:
        return "Phase 31 requires exactly 2 hero cards."
    expected_board_count = {"flop": 3, "turn": 4, "river": 5}.get(situation.street.value)
    if expected_board_count is None:
        return "Phase 31 supports flop, turn, and river spots only."
    if len(situation.board_cards) != expected_board_count:
        return f"{situation.street.value} spot requires exactly {expected_board_count} board cards."
    if situation.player_to_act not in {player.seat for player in active_players}:
        return "Acting seat must belong to an active player."
    return None


def _detail_for_drill_item(db: Session, item) -> SolutionDetailResponse:
    spot = get_spot_definition(db, item.spot_id)
    config = get_solver_config_version(db, item.config_id)
    if spot is None:
        raise HTTPException(status_code=404, detail=f"Spot not found: {item.spot_id}")
    if config is None:
        raise HTTPException(status_code=404, detail=f"Solver config not found: {item.config_id}")
    solution = get_solution_record(db, build_solution_id(item.spot_id, item.config_id))
    return _build_solution_detail_response(db, spot, config, solution)


def _build_drill_session_item_read(db: Session, item) -> DrillSessionItemRead:
    try:
        detail = _detail_for_drill_item(db, item)
    except HTTPException:
        detail = None
    data = DrillSessionItemRead.model_validate(item)
    data.detail = detail
    return data


def _build_drill_session_summary(items) -> DrillSessionSummary:
    answered_items = [item for item in items if item.status == "answered"]
    correct_count = len([item for item in answered_items if item.is_correct == 1])
    incorrect_count = len([item for item in answered_items if item.is_correct == 0])
    ungraded_count = len([item for item in answered_items if item.is_correct is None])
    graded_count = correct_count + incorrect_count
    return DrillSessionSummary(
        total_count=len(items),
        answered_count=len(answered_items),
        pending_count=len([item for item in items if item.status == "pending"]),
        skipped_count=len([item for item in items if item.status == "skipped"]),
        correct_count=correct_count,
        incorrect_count=incorrect_count,
        ungraded_count=ungraded_count,
        accuracy_percent=round(correct_count / graded_count * 100, 2) if graded_count else 0.0,
    )


def _build_drill_session_response(db: Session, session) -> DrillSessionResponse:
    items = list_drill_session_items(db, session.session_id)
    reads = [_build_drill_session_item_read(db, item) for item in items]
    current_item = next((item for item in reads if item.status == "pending"), None)
    return DrillSessionResponse(
        session=DrillSessionRead.model_validate(session),
        items=reads,
        current_item=current_item,
        summary=_build_drill_session_summary(items),
    )


def _calculate_kb_build_coverage(db: Session, pack_id: str, batch_id: int) -> Dict[str, object]:
    pack_items = list_spot_pack_items(db, pack_id) if pack_id else []
    batch_items = list_batch_solve_items(db, batch_id) if batch_id else []
    return calculate_kb_coverage(pack_items, batch_items, list_solution_records(db), list_solver_config_versions(db))


def _build_kb_summary(db: Session, build) -> KnowledgeBaseBuildSummary:
    pack = get_spot_pack(db, build.pack_id) if build.pack_id else None
    batch = get_batch_solve_job(db, build.batch_id) if build.batch_id else None
    coverage = json.loads(build.coverage_json or "{}")
    if pack is not None and batch is not None:
        coverage = _calculate_kb_build_coverage(db, pack.pack_id, batch.id)
        build = update_knowledge_base_build(
            db,
            build,
            solved_count=int(coverage.get("solved_count", 0)),
            failed_count=int(coverage.get("failed_count", 0)),
            coverage_json=json.dumps(coverage, sort_keys=True, separators=(",", ":")),
        )
    return KnowledgeBaseBuildSummary(
        build=KnowledgeBaseBuildRead.model_validate(build),
        pack=SpotPackRead.model_validate(pack) if pack else None,
        batch=BatchSolveRead.model_validate(batch) if batch else None,
        coverage=coverage,
    )


def _build_mvp_readiness(db: Session) -> MvpReadinessResponse:
    inventory = _build_kb_inventory(db)
    configs_by_id = {config.config_id: config for config in list_solver_config_versions(db)}
    spots_by_id = {spot.spot_id: spot for spot in list_spot_definitions(db)}
    solutions = list_solution_records(db)

    mvp_spot_count = 0
    mvp_done_count = 0
    mvp_validated_count = 0
    mvp_ev_backed_count = 0
    mvp_real_solver_count = 0
    parse_error_count = 0

    for solution in solutions:
        spot = spots_by_id.get(solution.spot_id)
        if spot is None:
            continue
        try:
            situation = PokerSituation.model_validate(json.loads(spot.situation_json))
        except (json.JSONDecodeError, ValidationError):
            parse_error_count += 1
            continue
        if not evaluate_mvp_situation(situation).in_scope:
            continue
        mvp_spot_count += 1
        if solution.status == "done":
            mvp_done_count += 1
        if solution.quality_status == "validated":
            mvp_validated_count += 1
        if solution.ev_source == "texas_solver_action_evs":
            mvp_ev_backed_count += 1
        config = configs_by_id.get(solution.config_id)
        if config and is_real_solver_kind(config.solver_kind):
            mvp_real_solver_count += 1

    exact_ready_count = 0
    for solution in solutions:
        config = configs_by_id.get(solution.config_id)
        if (
            solution.status == "done"
            and solution.quality_status == "validated"
            and solution.ev_source == "texas_solver_action_evs"
            and config
            and is_real_solver_kind(config.solver_kind)
        ):
            spot = spots_by_id.get(solution.spot_id)
            if spot is None:
                continue
            try:
                situation = PokerSituation.model_validate(json.loads(spot.situation_json))
            except (json.JSONDecodeError, ValidationError):
                continue
            if evaluate_mvp_situation(situation).in_scope:
                exact_ready_count += 1

    warnings = list(inventory.warnings)
    if parse_error_count:
        warnings.append(f"{parse_error_count} saved spots could not be parsed for MVP readiness.")
    if exact_ready_count == 0:
        warnings.append("No MVP exact-ready EV-backed solutions were found in the local database.")

    coverage = {
        "total_solution_records": len(solutions),
        "mvp_solution_records": mvp_spot_count,
        "mvp_done_solution_records": mvp_done_count,
        "mvp_validated_solution_records": mvp_validated_count,
        "mvp_ev_backed_solution_records": mvp_ev_backed_count,
        "mvp_real_solver_solution_records": mvp_real_solver_count,
        "mvp_exact_ready_solution_records": exact_ready_count,
        "global_solution_counts": inventory.solution_counts,
    }
    recommendation = (
        "MVP scope has exact-ready solved records. Use /decision/advice and accept source=library only."
        if exact_ready_count
        else "Build and activate EV-backed validated BTN_vs_BB SRP flop 30/40bb solutions before calling this MVP reliable."
    )
    return MvpReadinessResponse(
        scope_id=MVP_SCOPE_ID,
        title=MVP_TITLE,
        quality_rules=MVP_QUALITY_RULES,
        primary_build_id=inventory.primary_build_id,
        active_build_ids=inventory.active_build_ids,
        coverage=coverage,
        known_gaps=MVP_KNOWN_GAPS,
        warnings=warnings,
        recommendation=recommendation,
    )


def _build_mvp_recommended_config(db: Session) -> MvpRecommendedConfigResponse:
    configs = list_solver_config_versions(db)
    if not configs:
        return MvpRecommendedConfigResponse(
            available_count=0,
            recommendation="Создайте solver config перед запуском MVP solving.",
            warnings=["В базе нет solver config, поэтому MVP batch нельзя создать автоматически."],
        )

    def priority(config) -> int:
        solver_kind = (config.solver_kind or "").lower()
        if solver_kind == "texas_solver":
            return 0
        if is_real_solver_kind(solver_kind):
            return 1
        return 2

    recommended = sorted(configs, key=priority)[0]
    solver_kind = recommended.solver_kind or ""
    is_real = is_real_solver_kind(solver_kind)
    is_demo = is_demo_solver_kind(solver_kind)
    warnings = []
    if is_demo:
        warnings.append("Этот config подходит для проверки pipeline, но не для настоящего GTO-like MVP.")
    if not is_real:
        warnings.append("Для exact-ready MVP нужен real solver config, например texas_solver.")

    recommendation = (
        "Используйте этот real solver config для MVP solving."
        if is_real
        else "Используйте этот demo config только для теста pipeline; затем создайте real solver config."
    )
    return MvpRecommendedConfigResponse(
        config_id=recommended.config_id,
        name=recommended.name,
        solver_kind=recommended.solver_kind,
        solver_version=recommended.solver_version,
        is_real=is_real,
        is_demo=is_demo,
        needs_config=False,
        available_count=len(configs),
        recommendation=recommendation,
        warnings=warnings,
    )


def _build_mvp_coverage_payload(db: Session) -> Dict[str, Any]:
    configs_by_id = {config.config_id: config for config in list_solver_config_versions(db)}
    return build_mvp_coverage(list_spot_definitions(db), list_solution_records(db), configs_by_id)


def _build_mvp_batch_backlog(db: Session) -> Dict[str, Any]:
    backlog = {
        "batch_count": 0,
        "queued_count": 0,
        "running_count": 0,
        "done_count": 0,
        "failed_count": 0,
        "skipped_count": 0,
        "cancelled_count": 0,
        "warning_count": 0,
        "batch_ids": [],
    }
    for batch in list_batch_solve_jobs(db):
        try:
            _resolve_mvp_pack_for_batch(db, batch)
        except HTTPException:
            continue
        backlog["batch_count"] += 1
        backlog["batch_ids"].append(batch.id)
        backlog["queued_count"] += batch.queued_count or 0
        backlog["running_count"] += batch.running_count or 0
        backlog["done_count"] += batch.done_count or 0
        backlog["failed_count"] += batch.failed_count or 0
        backlog["skipped_count"] += batch.skipped_count or 0
        backlog["cancelled_count"] += batch.cancelled_count or 0
        if batch.status == "warning":
            backlog["warning_count"] += 1
    return backlog


def _build_mvp_missing_batch_plan(db: Session, payload: MvpMissingCoverageBatchRequest) -> MvpMissingCoverageBatchResponse:
    if get_solver_config_version(db, payload.config_id) is None:
        raise HTTPException(status_code=404, detail="Solver config not found")

    coverage = _build_mvp_coverage_payload(db)
    params, generated, selected_cells = generate_missing_mvp_spots(
        coverage["top_missing_cells"],
        config_id=payload.config_id,
        max_cells=payload.max_cells,
        boards_per_cell=payload.boards_per_cell,
        hands_per_cell=payload.hands_per_cell,
        name=f"{payload.name} {uuid.uuid4().hex[:8]}",
    )
    warnings = []
    if not selected_cells:
        warnings.append("No missing MVP cells were found.")
    if selected_cells and not generated:
        warnings.append("Missing cells were selected, but no matching spots were generated.")
    if not generated:
        return MvpMissingCoverageBatchResponse(
            scope_id=MVP_SCOPE_ID,
            dry_run=payload.dry_run,
            selected_cells=selected_cells,
            generation_request=params.model_dump(mode="json"),
            warnings=warnings,
            next_step="No batch was created because there are no generated MVP spots.",
        )

    existing_spot_ids = {item.spot_id for item in list_spot_definitions(db)}
    generated_spot_ids = [build_spot_id(item.situation) for item in generated]
    existing_count = len([spot_id for spot_id in generated_spot_ids if spot_id in existing_spot_ids])
    new_count = len(generated_spot_ids) - existing_count
    sample_spots = [_mvp_generated_spot_preview(item) for item in generated[:10]]

    if payload.dry_run:
        done_solution_ids = {
            solution.solution_id
            for solution in list_solution_records(db)
            if solution.status == "done"
        }
        skipped_count = len(
            [
                spot_id
                for spot_id in generated_spot_ids
                if payload.skip_existing and build_solution_id(spot_id, payload.config_id) in done_solution_ids
            ]
        )
        queued_count = len(generated_spot_ids) - skipped_count
        return MvpMissingCoverageBatchResponse(
            scope_id=MVP_SCOPE_ID,
            dry_run=True,
            selected_cells=selected_cells,
            generated_count=len(generated),
            new_spot_count=new_count,
            existing_spot_count=existing_count,
            queued_count=queued_count,
            skipped_count=skipped_count,
            generation_request=params.model_dump(mode="json"),
            sample_spots=sample_spots,
            warnings=warnings,
            next_step="Set dry_run=false to create the spot pack and batch solve job.",
        )

    pack = create_or_get_spot_pack(db, params, generated)
    items = list_spot_pack_items(db, pack.pack_id)
    try:
        batch = create_batch_solve_job(db, payload.name, [item.spot_id for item in items], payload.config_id, payload.skip_existing)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    batch_items = list_batch_solve_items(db, batch.id)
    queued_count = len([item for item in batch_items if item.status == "queued"])
    skipped_count = len([item for item in batch_items if item.status == "skipped"])
    return MvpMissingCoverageBatchResponse(
        scope_id=MVP_SCOPE_ID,
        dry_run=False,
        pack=SpotPackRead.model_validate(pack),
        batch=BatchSolveRead.model_validate(batch),
        selected_cells=selected_cells,
        generated_count=len(generated),
        new_spot_count=new_count,
        existing_spot_count=existing_count,
        queued_count=queued_count,
        skipped_count=skipped_count,
        generation_request=params.model_dump(mode="json"),
        sample_spots=sample_spots,
        warnings=warnings,
        next_step=f"Run POST /batch-solve/{batch.id}/run for a synchronous solve, or start the batch worker.",
    )


def _build_mvp_solve_next(db: Session, payload: MvpSolveNextRequest) -> MvpSolveNextResponse:
    coverage_before = _build_mvp_coverage_payload(db)
    plan = _build_mvp_missing_batch_plan(
        db,
        MvpMissingCoverageBatchRequest(
            config_id=payload.config_id,
            name=f"MVP one-click {uuid.uuid4().hex[:8]}",
            max_cells=payload.max_cells,
            boards_per_cell=payload.boards_per_cell,
            hands_per_cell=payload.hands_per_cell,
            skip_existing=payload.skip_existing,
            dry_run=payload.dry_run,
        ),
    )
    if payload.dry_run or plan.batch is None:
        coverage_after = _build_mvp_coverage_payload(db)
        next_step = plan.next_step
        if payload.dry_run and plan.generated_count:
            next_step = "Dry-run complete. Set dry_run=false to create the batch and run the first chunk."
        return MvpSolveNextResponse(
            scope_id=MVP_SCOPE_ID,
            dry_run=payload.dry_run,
            created_batch=False,
            pack=plan.pack,
            batch=plan.batch,
            selected_cells=plan.selected_cells,
            generated_count=plan.generated_count,
            new_spot_count=plan.new_spot_count,
            existing_spot_count=plan.existing_spot_count,
            queued_count=plan.queued_count,
            skipped_count=plan.skipped_count,
            requested_max_items=payload.max_items,
            coverage_before=_mvp_coverage_summary(coverage_before),
            coverage_after=_mvp_coverage_summary(coverage_after),
            warnings=plan.warnings,
            next_step=next_step,
        )

    before = BatchSolveRead.model_validate(plan.batch)
    request = BatchSolveRunRequest(
        max_items=payload.max_items,
        retry_failed=payload.retry_failed,
        stop_on_error=payload.stop_on_error,
    )
    try:
        updated = run_batch_solve(db, before.id, request, worker_id="mvp-one-click")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    after = BatchSolveRead.model_validate(updated)
    coverage_after = _build_mvp_coverage_payload(db)
    return MvpSolveNextResponse(
        scope_id=MVP_SCOPE_ID,
        dry_run=False,
        created_batch=True,
        pack=plan.pack,
        batch=after,
        selected_cells=plan.selected_cells,
        generated_count=plan.generated_count,
        new_spot_count=plan.new_spot_count,
        existing_spot_count=plan.existing_spot_count,
        queued_count=plan.queued_count,
        skipped_count=plan.skipped_count,
        requested_max_items=payload.max_items,
        processed_count=max(0, (after.done_count + after.failed_count) - (before.done_count + before.failed_count)),
        done_delta=after.done_count - before.done_count,
        failed_delta=after.failed_count - before.failed_count,
        queued_delta=after.queued_count - before.queued_count,
        skipped_delta=after.skipped_count - before.skipped_count,
        coverage_before=_mvp_coverage_summary(coverage_before),
        coverage_after=_mvp_coverage_summary(coverage_after),
        warnings=plan.warnings,
        next_step=_mvp_batch_next_step(after),
    )


def _run_mvp_batch_until_limit(db: Session, batch, payload: MvpRunUntilLimitRequest) -> MvpRunUntilLimitResponse:
    if payload.max_chunks * payload.max_items_per_chunk > 250:
        raise HTTPException(status_code=422, detail="max_chunks * max_items_per_chunk must be <= 250")

    pack, warnings = _resolve_mvp_pack_for_batch(db, batch)
    coverage_before = _build_mvp_coverage_payload(db)
    before_run = BatchSolveRead.model_validate(get_batch_solve_job(db, batch.id) or batch)

    if payload.dry_run:
        planned_items = min(before_run.queued_count, payload.max_chunks * payload.max_items_per_chunk)
        planned_chunks = 0 if planned_items <= 0 else min(payload.max_chunks, (planned_items + payload.max_items_per_chunk - 1) // payload.max_items_per_chunk)
        dry_warnings = list(warnings)
        if planned_items == 0:
            dry_warnings.append("No queued MVP batch items are available for this run plan.")
        return MvpRunUntilLimitResponse(
            scope_id=MVP_SCOPE_ID,
            dry_run=True,
            batch=before_run,
            pack=SpotPackRead.model_validate(pack),
            requested_max_chunks=payload.max_chunks,
            requested_max_items_per_chunk=payload.max_items_per_chunk,
            coverage_before=_mvp_coverage_summary(coverage_before),
            coverage_after=_mvp_coverage_summary(coverage_before),
            stopped_reason="dry_run",
            warnings=dry_warnings,
            next_step=f"Dry-run complete. A real run can process up to {planned_items} items across {planned_chunks} chunks.",
        )

    iterations: List[MvpRunChunkIteration] = []
    stopped_reason = "max_chunks_reached"
    current = before_run
    for index in range(1, payload.max_chunks + 1):
        if payload.stop_when_queue_empty and current.queued_count <= 0:
            stopped_reason = "queue_empty"
            break

        request = BatchSolveRunRequest(
            max_items=payload.max_items_per_chunk,
            retry_failed=payload.retry_failed,
            stop_on_error=payload.stop_on_error,
        )
        try:
            updated = run_batch_solve(db, current.id, request, worker_id="mvp-limit-runner")
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        after = BatchSolveRead.model_validate(updated)
        processed = max(0, (after.done_count + after.failed_count) - (current.done_count + current.failed_count))
        iteration = MvpRunChunkIteration(
            index=index,
            batch_id=after.id,
            processed_count=processed,
            done_delta=after.done_count - current.done_count,
            failed_delta=after.failed_count - current.failed_count,
            queued_delta=after.queued_count - current.queued_count,
            skipped_delta=after.skipped_count - current.skipped_count,
            queued_after=after.queued_count,
            failed_after=after.failed_count,
            progress_percent_after=after.progress_percent,
        )
        iterations.append(iteration)
        current = after

        if processed == 0:
            stopped_reason = "no_progress"
            iteration.stopped_after_iteration = True
            iteration.note = "No items were processed in this chunk."
            break
        if payload.stop_on_error and iteration.failed_delta > 0:
            stopped_reason = "error"
            iteration.stopped_after_iteration = True
            iteration.note = "Failed items appeared and stop_on_error is enabled."
            break
        if payload.stop_when_queue_empty and current.queued_count <= 0:
            stopped_reason = "queue_empty"
            iteration.stopped_after_iteration = True
            iteration.note = "Queue is empty after this chunk."
            break

    refreshed = BatchSolveRead.model_validate(get_batch_solve_job(db, batch.id) or current)
    coverage_after = _build_mvp_coverage_payload(db)
    total_processed = sum(item.processed_count for item in iterations)
    return MvpRunUntilLimitResponse(
        scope_id=MVP_SCOPE_ID,
        dry_run=False,
        batch=refreshed,
        pack=SpotPackRead.model_validate(pack),
        requested_max_chunks=payload.max_chunks,
        requested_max_items_per_chunk=payload.max_items_per_chunk,
        iterations=iterations,
        total_processed_count=total_processed,
        total_done_delta=sum(item.done_delta for item in iterations),
        total_failed_delta=sum(item.failed_delta for item in iterations),
        total_queued_delta=sum(item.queued_delta for item in iterations),
        total_skipped_delta=sum(item.skipped_delta for item in iterations),
        coverage_before=_mvp_coverage_summary(coverage_before),
        coverage_after=_mvp_coverage_summary(coverage_after),
        stopped_reason=stopped_reason,
        warnings=warnings,
        next_step=_mvp_batch_next_step(refreshed),
    )


def _mvp_run_job_status_response(run, warnings: Optional[List[str]] = None) -> MvpRunJobStatusResponse:
    result = None
    result_json = getattr(run, "result_json", None)
    if result_json:
        try:
            result = parse_mvp_run_result(result_json)
        except ValidationError:
            warnings = list(warnings or []) + ["Stored MVP run result could not be parsed."]
    next_step = "Run job is queued. Execute it now or wait for a future worker."
    if run.status == "running":
        next_step = "Cancellation requested; worker will stop after the current chunk." if getattr(run, "cancel_requested", False) else "Run job is running."
    elif run.status == "done":
        next_step = "Run job completed. Review coverage/readiness and continue if needed."
    elif run.status == "failed":
        next_step = "Run job failed. Inspect the error before retrying."
    elif run.status == "cancelled":
        next_step = "Run job was cancelled."
    return MvpRunJobStatusResponse(
        run=_mvp_run_job_read(run),
        result=result,
        warnings=warnings or [],
        next_step=next_step,
    )


def _mvp_run_job_read(run) -> MvpRunJobRead:
    now = datetime.utcnow()
    claim_expires_at = getattr(run, "claim_expires_at", None)
    progress = parse_mvp_run_progress(run)
    payload = {
        "id": run.id,
        "batch_id": run.batch_id,
        "status": run.status,
        "max_chunks": run.max_chunks,
        "max_items_per_chunk": run.max_items_per_chunk,
        "retry_failed": run.retry_failed,
        "stop_on_error": run.stop_on_error,
        "stop_when_queue_empty": run.stop_when_queue_empty,
        "total_processed_count": run.total_processed_count,
        "total_done_delta": run.total_done_delta,
        "total_failed_delta": run.total_failed_delta,
        "stopped_reason": run.stopped_reason,
        "error": run.error,
        "claimed_by": getattr(run, "claimed_by", None),
        "claimed_at": getattr(run, "claimed_at", None),
        "heartbeat_at": getattr(run, "heartbeat_at", None),
        "claim_expires_at": claim_expires_at,
        "attempt_count": getattr(run, "attempt_count", 0) or 0,
        "is_claim_expired": bool(claim_expires_at and claim_expires_at < now),
        "cancel_requested": bool(getattr(run, "cancel_requested", False)),
        "cancel_requested_at": getattr(run, "cancel_requested_at", None),
        "cancel_requested_by": getattr(run, "cancel_requested_by", None),
        "cancel_reason": getattr(run, "cancel_reason", None),
        "progress": progress,
        "last_progress_at": getattr(run, "last_progress_at", None),
        "current_chunk_index": getattr(run, "current_chunk_index", 0) or 0,
        "processed_chunks_count": getattr(run, "processed_chunks_count", 0) or 0,
        "created_at": run.created_at,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
    }
    return MvpRunJobRead.model_validate(payload)


def _mvp_run_event_read(event) -> MvpRunEventRead:
    try:
        metadata = json.loads(event.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {"raw": event.metadata_json}
    return MvpRunEventRead(
        id=event.id,
        run_id=event.run_id,
        batch_id=event.batch_id,
        worker_id=event.worker_id,
        event_type=event.event_type,
        message=event.message,
        metadata=metadata if isinstance(metadata, dict) else {"value": metadata},
        created_at=event.created_at,
    )


def _mvp_worker_status_read(worker) -> MvpWorkerStatusRead:
    now = datetime.utcnow()
    age = (now - worker.last_heartbeat_at).total_seconds() if worker.last_heartbeat_at else None
    metadata: Dict[str, Any] = {}
    try:
        metadata = json.loads(worker.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {}
    payload = {
        "worker_id": worker.worker_id,
        "status": worker.status,
        "last_heartbeat_at": worker.last_heartbeat_at,
        "last_run_job_id": worker.last_run_job_id,
        "processed_jobs_count": worker.processed_jobs_count,
        "failed_jobs_count": worker.failed_jobs_count,
        "last_error": worker.last_error,
        "metadata": metadata,
        "heartbeat_age_seconds": round(age, 2) if age is not None else None,
        "is_stale": bool(age is not None and age > 60 and worker.status in {"running", "idle"}),
        "started_at": worker.started_at,
        "stopped_at": worker.stopped_at,
        "updated_at": worker.updated_at,
    }
    return MvpWorkerStatusRead.model_validate(payload)


def _mvp_worker_alert_state_read(state) -> MvpWorkerAlertStateRead:
    return MvpWorkerAlertStateRead.model_validate({
        "alert_id": state.alert_id,
        "status": state.status if state.status in {"open", "acknowledged", "snoozed", "resolved"} else "open",
        "acknowledged_at": state.acknowledged_at,
        "acknowledged_by": state.acknowledged_by,
        "snoozed_until": state.snoozed_until,
        "assigned_to": state.assigned_to,
        "assigned_at": state.assigned_at,
        "assigned_by": state.assigned_by,
        "note": state.note,
        "created_at": state.created_at,
        "updated_at": state.updated_at,
    })


def _mvp_worker_alert_event_read(event) -> MvpWorkerAlertEventRead:
    try:
        metadata = json.loads(event.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {"raw": event.metadata_json}
    return MvpWorkerAlertEventRead.model_validate({
        "id": event.id,
        "alert_id": event.alert_id,
        "event_type": event.event_type,
        "actor": event.actor,
        "note": event.note,
        "previous_status": event.previous_status,
        "next_status": event.next_status,
        "snoozed_until": event.snoozed_until,
        "metadata": metadata if isinstance(metadata, dict) else {"value": metadata},
        "created_at": event.created_at,
    })


def _mvp_alert_notification_read(notification) -> MvpAlertNotificationRead:
    try:
        metadata = json.loads(notification.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {"raw": notification.metadata_json}
    return MvpAlertNotificationRead.model_validate({
        "id": notification.id,
        "alert_id": notification.alert_id,
        "notification_type": notification.notification_type,
        "severity": notification.severity,
        "recipient": notification.recipient,
        "channel": notification.channel,
        "status": notification.status,
        "dedupe_key": notification.dedupe_key,
        "message": notification.message,
        "metadata": metadata if isinstance(metadata, dict) else {"value": metadata},
        "attempt_count": getattr(notification, "attempt_count", 0) or 0,
        "max_attempts": getattr(notification, "max_attempts", 3) or 3,
        "next_retry_at": getattr(notification, "next_retry_at", None),
        "last_attempt_at": getattr(notification, "last_attempt_at", None),
        "dead_letter_at": getattr(notification, "dead_letter_at", None),
        "created_at": notification.created_at,
        "sent_at": notification.sent_at,
        "failed_at": notification.failed_at,
        "error": notification.error,
    })


def _mvp_notification_scheduler_state_read(state) -> MvpNotificationSchedulerStateRead:
    try:
        metadata = json.loads(state.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {"raw": state.metadata_json}
    return MvpNotificationSchedulerStateRead.model_validate({
        "scheduler_id": state.scheduler_id,
        "status": state.status if state.status in {"idle", "running", "failed", "stopped"} else "idle",
        "last_started_at": state.last_started_at,
        "last_finished_at": state.last_finished_at,
        "last_heartbeat_at": state.last_heartbeat_at,
        "last_created_count": state.last_created_count or 0,
        "last_skipped_count": state.last_skipped_count or 0,
        "last_error": state.last_error,
        "interval_seconds": state.interval_seconds or 30,
        "metadata": metadata if isinstance(metadata, dict) else {"value": metadata},
        "created_at": state.created_at,
        "updated_at": state.updated_at,
    })


def _mvp_notification_channel_config_read(config) -> MvpNotificationChannelConfigRead:
    try:
        metadata = json.loads(config.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {"raw": config.metadata_json}
    try:
        backoff_seconds = json.loads(config.backoff_seconds_json or "[]")
    except json.JSONDecodeError:
        backoff_seconds = [60, 300]
    if not isinstance(backoff_seconds, list):
        backoff_seconds = [60, 300]
    return MvpNotificationChannelConfigRead.model_validate({
        "channel": config.channel,
        "recipient": config.recipient,
        "enabled": bool(config.enabled),
        "min_severity": config.min_severity if config.min_severity in {"info", "warning", "critical"} else "info",
        "max_per_run": config.max_per_run or 20,
        "max_attempts": config.max_attempts or 3,
        "backoff_seconds": [int(item) for item in backoff_seconds],
        "dry_run": bool(config.dry_run),
        "metadata": metadata if isinstance(metadata, dict) else {"value": metadata},
        "created_at": config.created_at,
        "updated_at": config.updated_at,
    })


def _mvp_telegram_message_ref_read(ref) -> MvpTelegramMessageRefRead:
    try:
        metadata = json.loads(ref.metadata_json or "{}")
    except json.JSONDecodeError:
        metadata = {"raw": ref.metadata_json}
    return MvpTelegramMessageRefRead.model_validate({
        "id": ref.id,
        "alert_id": ref.alert_id,
        "notification_id": ref.notification_id,
        "chat_id": ref.chat_id,
        "message_id": ref.message_id,
        "channel": ref.channel,
        "recipient": ref.recipient,
        "status": ref.status,
        "metadata": metadata if isinstance(metadata, dict) else {"value": metadata},
        "created_at": ref.created_at,
        "updated_at": ref.updated_at,
        "last_update_at": ref.last_update_at,
        "last_update_error": ref.last_update_error,
    })


def _resolve_mvp_pack_for_batch(db: Session, batch) -> tuple:
    batch_items = list_batch_solve_items(db, batch.id)
    batch_spot_ids = {item.spot_id for item in batch_items}
    if not batch_spot_ids:
        raise HTTPException(status_code=400, detail="Batch has no items")

    candidates = []
    for pack in list_spot_packs(db):
        if pack.config_id != batch.config_id:
            continue
        pack_items = list_spot_pack_items(db, pack.pack_id)
        pack_spot_ids = {item.spot_id for item in pack_items}
        if batch_spot_ids and batch_spot_ids.issubset(pack_spot_ids):
            candidates.append((pack, pack_items, len(batch_spot_ids) == len(pack_spot_ids)))
    if not candidates:
        raise HTTPException(status_code=400, detail="Batch is not linked to an MVP spot pack")

    candidates.sort(key=lambda item: (not item[2], item[0].created_at))
    pack, pack_items, _ = candidates[0]
    warnings = _validate_mvp_pack(db, pack, pack_items)
    return pack, warnings


def _validate_mvp_pack(db: Session, pack, pack_items) -> List[str]:
    if pack.position_family != "BTN_vs_BB" or pack.street != "flop":
        raise HTTPException(status_code=400, detail="Batch pack is outside MVP position/street scope")
    try:
        params = json.loads(pack.generation_params_json or "{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="Batch pack has invalid generation params") from exc
    if params.get("action_line_template_id") != "flop_probe_check_to_ip":
        raise HTTPException(status_code=400, detail="Batch pack is outside MVP action-line scope")
    stack_bb = float(params.get("stack_bb") or 0)
    if stack_bb not in {30.0, 40.0}:
        raise HTTPException(status_code=400, detail="Batch pack is outside MVP stack buckets")

    total = 0
    in_scope = 0
    warnings: List[str] = []
    for item in pack_items:
        spot = get_spot_definition(db, item.spot_id)
        if spot is None:
            warnings.append(f"Pack item references missing spot {item.spot_id}.")
            continue
        total += 1
        try:
            situation = PokerSituation.model_validate_json(spot.situation_json)
        except ValidationError:
            continue
        if evaluate_mvp_situation(situation).in_scope:
            in_scope += 1
    if total == 0:
        raise HTTPException(status_code=400, detail="Batch pack has no readable spot definitions")
    ratio = in_scope / total
    if ratio < 0.8:
        raise HTTPException(status_code=400, detail="Batch pack does not contain enough MVP-scope spots")
    if in_scope != total:
        warnings.append(f"{total - in_scope} pack spots are outside strict MVP scope.")
    return warnings


def _build_mvp_batch_status(db: Session, batch, pack, warnings: List[str]) -> MvpBatchStatusResponse:
    refreshed = get_batch_solve_job(db, batch.id) or batch
    coverage = _build_mvp_coverage_payload(db)
    batch_read = BatchSolveRead.model_validate(refreshed)
    return MvpBatchStatusResponse(
        scope_id=MVP_SCOPE_ID,
        batch=batch_read,
        pack=SpotPackRead.model_validate(pack),
        total_count=batch_read.total_count,
        queued_count=batch_read.queued_count,
        running_count=batch_read.running_count,
        done_count=batch_read.done_count,
        failed_count=batch_read.failed_count,
        skipped_count=batch_read.skipped_count,
        progress_percent=batch_read.progress_percent,
        mvp_coverage_percent=float(coverage.get("coverage_percent", 0.0)),
        mvp_exact_ready_percent=float(coverage.get("exact_ready_percent", 0.0)),
        can_continue=batch_read.queued_count > 0 or batch_read.failed_count > 0,
        warnings=warnings,
        next_step=_mvp_batch_next_step(batch_read),
    )


def _mvp_coverage_summary(coverage: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "scope_id": coverage.get("scope_id", MVP_SCOPE_ID),
        "covered_cells": coverage.get("covered_cells", 0),
        "missing_cells": coverage.get("missing_cells", 0),
        "exact_ready_cells": coverage.get("exact_ready_cells", 0),
        "coverage_percent": coverage.get("coverage_percent", 0.0),
        "exact_ready_percent": coverage.get("exact_ready_percent", 0.0),
    }


def _mvp_batch_next_step(batch) -> str:
    if batch.queued_count > 0:
        return "Run another MVP chunk until queued_count reaches 0."
    if batch.failed_count > 0:
        return "Inspect failures or run with retry_failed=true after fixing the cause."
    return "Re-check /mvp/coverage and /mvp/readiness; this batch has no queued items."


def _mvp_generated_spot_preview(item) -> Dict[str, Any]:
    return {
        "spot_id": build_spot_id(item.situation),
        "board_cards": item.situation.board_cards,
        "hero_cards": item.situation.hero_cards,
        "stack_bb": item.situation.players[1].stack if len(item.situation.players) > 1 else None,
        "board_tags": item.board_tags,
        "hero_tags": item.hero_tags,
        "action_line_tags": item.action_line_tags,
        "node_path": item.node_path,
    }


def _build_kb_inventory(db: Session) -> KnowledgeBaseInventoryResponse:
    builds = []
    warnings: list[str] = []
    active_build_ids: list[str] = []
    archived_build_ids: list[str] = []
    recommended_archive_build_ids: list[str] = []
    primary_candidate_ids: list[str] = []
    build_status_counts: dict[str, int] = {}
    primary_rows = [build for build in list_knowledge_base_builds(db) if build.is_primary]
    primary_build_id = primary_rows[0].build_id if len(primary_rows) == 1 else None
    previous_primary_build_ids = [primary_rows[0].activated_from_build_id] if primary_rows and primary_rows[0].activated_from_build_id else []
    solution_counts = {
        "total": len(list_solution_records(db)),
        "real": 0,
        "demo": 0,
        "validated": 0,
        "ev_backed": 0,
    }
    configs_by_id = {config.config_id: config for config in list_solver_config_versions(db)}
    for solution in list_solution_records(db):
        config = configs_by_id.get(solution.config_id)
        if config and is_real_solver_kind(config.solver_kind):
            solution_counts["real"] += 1
        if config and is_demo_solver_kind(config.solver_kind):
            solution_counts["demo"] += 1
        if solution.quality_status == "validated":
            solution_counts["validated"] += 1
        if solution.ev_source == "texas_solver_action_evs":
            solution_counts["ev_backed"] += 1

    for build in list_knowledge_base_builds(db):
        summary = _build_kb_summary(db, build)
        config = get_solver_config_version(db, summary.build.config_id)
        coverage = summary.coverage
        ev_distribution = _ev_source_distribution_for_build(db, summary.build.pack_id, summary.build.config_id)
        duplicate_count = _duplicate_spot_count(db, summary.build.pack_id)
        usage_status = _kb_usage_status(summary, config, ev_distribution)
        recommendation = _kb_usage_recommendation(usage_status)
        build_status_counts[usage_status] = build_status_counts.get(usage_status, 0) + 1
        if usage_status in {"active", "primary"}:
            active_build_ids.append(summary.build.build_id)
        if usage_status == "archived":
            archived_build_ids.append(summary.build.build_id)
        if usage_status in {"demo", "diagnostic"}:
            recommended_archive_build_ids.append(summary.build.build_id)
        if usage_status in {"demo", "diagnostic"}:
            warnings.append(f"Build {summary.build.build_id} is {usage_status}; do not use it as the primary real EV-backed source.")
        if duplicate_count:
            warnings.append(f"Build {summary.build.build_id} has {duplicate_count} duplicate spot ids inside its pack.")
        builds.append(
            KnowledgeBaseInventoryBuild(
                build_id=summary.build.build_id,
                name=summary.build.name,
                status=summary.build.status,
                usage_status=usage_status,
                is_archived=bool(summary.build.is_archived),
                archived_at=summary.build.archived_at,
                is_primary=bool(summary.build.is_primary),
                primary_at=summary.build.primary_at,
                activated_from_build_id=summary.build.activated_from_build_id,
                scope_id=summary.build.scope_id,
                config_id=summary.build.config_id,
                solver_kind=config.solver_kind if config else None,
                pack_id=summary.build.pack_id,
                batch_id=summary.build.batch_id,
                planned_count=summary.build.planned_count,
                solved_count=summary.build.solved_count,
                failed_count=summary.build.failed_count,
                solved_percent=float(coverage.get("solved_percent", 0.0)),
                quality_status_distribution=coverage.get("quality_status_distribution", {}),
                solver_kind_distribution=coverage.get("solver_kind_distribution", {}),
                solver_source_distribution=coverage.get("solver_source_distribution", {}),
                ev_source_distribution=ev_distribution,
                duplicate_spot_count=duplicate_count,
                recommendation=recommendation,
            )
        )
        readiness = _build_kb_readiness(db, build)
        if readiness.can_activate and not summary.build.is_primary:
            primary_candidate_ids.append(summary.build.build_id)
    if not active_build_ids:
        warnings.append("No active real EV-backed knowledge-base build is available.")
    if len(active_build_ids) > 1 and not primary_rows:
        warnings.append(f"Multiple active knowledge-base builds are available: {', '.join(active_build_ids)}.")
    if not primary_rows:
        warnings.append("No explicit primary knowledge-base build is selected.")
    if len(primary_rows) > 1:
        warnings.append(f"Multiple explicit primary knowledge-base builds are selected: {', '.join(build.build_id for build in primary_rows)}.")
    if primary_rows and primary_rows[0].is_archived:
        warnings.append(f"Primary build {primary_rows[0].build_id} is archived.")
    if primary_rows:
        primary_summary = _build_kb_summary(db, primary_rows[0])
        primary_ev = _ev_source_distribution_for_build(db, primary_summary.build.pack_id, primary_summary.build.config_id)
        if primary_ev.get("texas_solver_action_evs", 0) != primary_summary.build.planned_count:
            warnings.append(f"Primary build {primary_summary.build.build_id} is not fully EV-backed.")
    return KnowledgeBaseInventoryResponse(
        builds=builds,
        solution_counts=solution_counts,
        build_status_counts=build_status_counts,
        primary_build_id=primary_build_id,
        primary_candidate_ids=primary_candidate_ids,
        previous_primary_build_ids=previous_primary_build_ids,
        active_build_ids=active_build_ids,
        archived_build_ids=archived_build_ids,
        recommended_archive_build_ids=recommended_archive_build_ids,
        warnings=warnings,
    )


def _build_kb_expansion_preview(db: Session, scope_id: str, config_id: str, generated) -> KnowledgeBaseExpansionPreviewResponse:
    spot_ids = [build_spot_id(item.situation) for item in generated]
    seen: Set[str] = set()
    duplicate_in_preview_count = 0
    for spot_id in spot_ids:
        if spot_id in seen:
            duplicate_in_preview_count += 1
        seen.add(spot_id)

    existing_spot_ids = {item.spot_id for item in list_spot_definitions(db)}
    solutions_by_id = {solution.solution_id: solution for solution in list_solution_records(db)}
    open_batch_status_by_solution = _open_batch_status_by_solution(db)
    archived_only_ids = _archived_only_solution_ids(db)
    board_distribution: dict[str, int] = {}
    hero_distribution: dict[str, int] = {}
    solved_count = 0
    queued_count = 0
    running_count = 0
    failed_count = 0
    skipped_count = 0
    archived_overlap_count = 0
    existing_preview_ids: list[str] = []
    new_preview_ids: list[str] = []

    for generated_item, spot_id in zip(generated, spot_ids):
        _count_many(board_distribution, generated_item.board_tags)
        _count_many(hero_distribution, generated_item.hero_tags)
        solution_id = build_solution_id(spot_id, config_id)
        solution = solutions_by_id.get(solution_id)
        status = solution.status if solution else open_batch_status_by_solution.get(solution_id)
        if solution_id in archived_only_ids:
            status = open_batch_status_by_solution.get(solution_id)
        if spot_id in existing_spot_ids:
            existing_preview_ids.append(spot_id)
        else:
            new_preview_ids.append(spot_id)
        if solution_id in archived_only_ids:
            archived_overlap_count += 1
        if status == "done":
            solved_count += 1
        elif status == "queued":
            queued_count += 1
        elif status == "running":
            running_count += 1
        elif status == "failed":
            failed_count += 1
        elif status == "skipped":
            skipped_count += 1

    total_spots = len(spot_ids)
    unavailable_count = total_spots - solved_count - queued_count - running_count - failed_count - skipped_count
    warnings: list[str] = []
    if duplicate_in_preview_count:
        warnings.append(f"Preview contains {duplicate_in_preview_count} duplicate spot ids.")
    if archived_overlap_count:
        warnings.append(f"{archived_overlap_count} generated solutions only overlap archived builds.")
    recommendation = "create_candidate_build"
    if unavailable_count == 0 and solved_count == total_spots:
        recommendation = "already_covered"
    elif failed_count:
        recommendation = "review_failed_before_expanding"
    elif duplicate_in_preview_count:
        recommendation = "review_duplicates"
    return KnowledgeBaseExpansionPreviewResponse(
        scope_id=scope_id,
        config_id=config_id,
        total_spots=total_spots,
        unique_spot_count=len(seen),
        duplicate_in_preview_count=duplicate_in_preview_count,
        existing_spot_count=len(set(existing_preview_ids)),
        new_spot_count=len(set(new_preview_ids)),
        solved_count=solved_count,
        queued_count=queued_count,
        running_count=running_count,
        failed_count=failed_count,
        skipped_count=skipped_count,
        archived_overlap_count=archived_overlap_count,
        board_texture_distribution=board_distribution,
        hero_bucket_distribution=hero_distribution,
        sample_new_spot_ids=list(dict.fromkeys(new_preview_ids))[:5],
        sample_existing_spot_ids=list(dict.fromkeys(existing_preview_ids))[:5],
        warnings=warnings,
        recommendation=recommendation,
    )


def _build_kb_readiness(db: Session, build) -> KnowledgeBaseReadinessResponse:
    summary = _build_kb_summary(db, build)
    coverage = summary.coverage
    config = get_solver_config_version(db, summary.build.config_id)
    ev_distribution = _ev_source_distribution_for_build(db, summary.build.pack_id, summary.build.config_id)
    usage_status = _kb_usage_status(summary, config, ev_distribution)
    planned = summary.build.planned_count
    solved = summary.build.solved_count
    failed = summary.build.failed_count
    queued = int(coverage.get("queued_count", 0))
    running = int(coverage.get("running_count", 0))
    skipped = int(coverage.get("skipped_count", 0))
    remaining = max(planned - solved - failed - skipped, 0)
    quality = coverage.get("quality_status_distribution", {})
    completed = solved + skipped
    validated_count = int(quality.get("validated", 0)) + int(quality.get("ok", 0))
    warning_count = int(quality.get("warning", 0))
    unknown_count = int(quality.get("unknown", 0))
    ev_backed_count = int(ev_distribution.get("texas_solver_action_evs", 0))
    warnings: list[str] = []
    blocking_reasons: list[str] = []
    recommendation: str = "continue"
    next_action = "run_next_chunk"
    message = "Candidate looks healthy; continue in controlled chunks."
    if summary.build.is_archived:
        recommendation = "archive_candidate"
        next_action = "restore_or_keep_archived"
        message = "Build is archived; restore it before continuing."
        blocking_reasons.append("build_archived")
    elif failed > 0 or warning_count > 0 or ev_distribution.get("not_available", 0) > 0:
        recommendation = "pause_and_debug"
        next_action = "debug_failed_or_warning_items"
        message = "Pause and debug quality, failed items, or missing EV before continuing."
        if failed > 0:
            blocking_reasons.append("failed_items")
        if warning_count > 0:
            blocking_reasons.append("quality_warnings")
        if ev_distribution.get("not_available", 0) > 0:
            blocking_reasons.append("missing_ev")
    elif planned > 0 and completed == planned and validated_count == planned and ev_backed_count == planned:
        recommendation = "ready_for_activation"
        next_action = "review_and_activate_candidate"
        message = "Build is fully solved, validated, and EV-backed."
    elif queued == 0 and running == 0 and remaining > 0:
        recommendation = "pause_and_debug"
        next_action = "requeue_or_rebuild_candidate"
        message = "No queued/running items remain, but the build is not fully solved."
        blocking_reasons.append("no_queued_items")
    if queued == 0 and running == 0 and remaining > 0 and recommendation == "continue":
        warnings.append("No queued/running items remain, but the build is not fully solved.")
    can_continue = recommendation == "continue" and queued > 0 and failed == 0
    can_activate = recommendation == "ready_for_activation"
    batch = get_batch_solve_job(db, summary.build.batch_id) if summary.build.batch_id else None
    return KnowledgeBaseReadinessResponse(
        build_id=summary.build.build_id,
        status=summary.build.status,
        usage_status=usage_status,
        recommendation=recommendation,
        next_action=next_action,
        can_continue=can_continue,
        can_activate=can_activate,
        blocking_reasons=blocking_reasons,
        planned_count=planned,
        solved_count=solved,
        failed_count=failed,
        queued_count=queued,
        running_count=running,
        skipped_count=skipped,
        remaining_count=remaining,
        completed_count=completed,
        solved_percent=float(coverage.get("solved_percent", 0.0)),
        validated_count=validated_count,
        ev_backed_count=ev_backed_count,
        unknown_count=unknown_count,
        warning_count=warning_count,
        failed_item_count=failed,
        quality_status_distribution=quality,
        ev_source_distribution=ev_distribution,
        estimated_seconds_remaining=batch.estimated_seconds_remaining if batch else None,
        message=message,
        warnings=warnings,
    )


def _compare_kb_builds(db: Session, build, other) -> KnowledgeBaseBuildCompareResponse:
    summary = _build_kb_summary(db, build)
    other_summary = _build_kb_summary(db, other)
    build_items = list_spot_pack_items(db, summary.build.pack_id) if summary.build.pack_id else []
    other_items = list_spot_pack_items(db, other_summary.build.pack_id) if other_summary.build.pack_id else []
    build_spots = {item.spot_id for item in build_items}
    other_spots = {item.spot_id for item in other_items}
    shared = build_spots.intersection(other_spots)
    build_only = build_spots - other_spots
    other_only = other_spots - build_spots
    build_ev = _ev_source_distribution_for_build(db, summary.build.pack_id, summary.build.config_id)
    other_ev = _ev_source_distribution_for_build(db, other_summary.build.pack_id, other_summary.build.config_id)
    build_quality = summary.coverage.get("quality_status_distribution", {})
    other_quality = other_summary.coverage.get("quality_status_distribution", {})
    shared_exact = len(
        [
            spot_id
            for spot_id in shared
            if get_solution_record(db, build_solution_id(spot_id, summary.build.config_id)) is not None
            and get_solution_record(db, build_solution_id(spot_id, other_summary.build.config_id)) is not None
        ]
    )
    warnings: list[str] = []
    recommendation = "primary_superset"
    if summary.build.failed_count > 0 or build_quality.get("warning", 0) > 0 or build_ev.get("not_available", 0) > 0:
        recommendation = "pause_and_debug"
        warnings.append("Compared build has failed, warning, or missing-EV items.")
    elif other_only:
        recommendation = "primary_missing_coverage"
        warnings.append(f"Compared build is missing {len(other_only)} spots from the other build.")
    elif not build_only:
        recommendation = "primary_equivalent"
    return KnowledgeBaseBuildCompareResponse(
        build_id=summary.build.build_id,
        other_build_id=other_summary.build.build_id,
        recommendation=recommendation,
        build_planned_count=summary.build.planned_count,
        other_planned_count=other_summary.build.planned_count,
        build_validated_count=int(build_quality.get("validated", 0)) + int(build_quality.get("ok", 0)),
        other_validated_count=int(other_quality.get("validated", 0)) + int(other_quality.get("ok", 0)),
        build_ev_backed_count=int(build_ev.get("texas_solver_action_evs", 0)),
        other_ev_backed_count=int(other_ev.get("texas_solver_action_evs", 0)),
        build_failed_count=summary.build.failed_count,
        other_failed_count=other_summary.build.failed_count,
        shared_spot_count=len(shared),
        build_only_spot_count=len(build_only),
        other_only_spot_count=len(other_only),
        shared_exact_solution_count=shared_exact,
        board_texture_delta=_distribution_delta(summary.coverage.get("board_texture_distribution", {}), other_summary.coverage.get("board_texture_distribution", {})),
        hero_bucket_delta=_distribution_delta(summary.coverage.get("hero_bucket_distribution", {}), other_summary.coverage.get("hero_bucket_distribution", {})),
        action_line_delta=_distribution_delta(summary.coverage.get("action_line_distribution", {}), other_summary.coverage.get("action_line_distribution", {})),
        range_profile_delta=_distribution_delta(summary.coverage.get("range_profile_distribution", {}), other_summary.coverage.get("range_profile_distribution", {})),
        warnings=warnings,
    )


def _build_kb_activation_decision(db: Session, build) -> KnowledgeBaseActivationDecisionResponse:
    readiness = _build_kb_readiness(db, build)
    primary_rows = [item for item in list_knowledge_base_builds(db) if item.is_primary and not item.is_archived]
    primary = primary_rows[0] if len(primary_rows) == 1 else None
    compare = _compare_kb_builds(db, build, primary) if primary is not None and primary.build_id != build.build_id else None
    warnings: list[str] = []
    if not readiness.can_activate:
        return KnowledgeBaseActivationDecisionResponse(
            build_id=build.build_id,
            current_primary_build_id=primary.build_id if primary else None,
            decision="not_ready" if readiness.recommendation != "pause_and_debug" else "pause_and_debug",
            can_activate=False,
            should_replace_primary=False,
            reason=readiness.message,
            compare_to_primary=compare,
            warnings=readiness.warnings + readiness.blocking_reasons,
        )
    if primary is None:
        return KnowledgeBaseActivationDecisionResponse(
            build_id=build.build_id,
            current_primary_build_id=None,
            decision="activate_as_primary",
            can_activate=True,
            should_replace_primary=True,
            reason="No current primary exists, so this ready build can become the primary.",
            compare_to_primary=None,
            warnings=["No current primary build is selected."],
        )
    if primary.build_id == build.build_id:
        return KnowledgeBaseActivationDecisionResponse(
            build_id=build.build_id,
            current_primary_build_id=primary.build_id,
            decision="activate_as_primary",
            can_activate=True,
            should_replace_primary=True,
            reason="Build is already the current primary.",
            compare_to_primary=None,
            warnings=[],
        )
    if compare is None:
        warnings.append("Could not compare build to current primary.")
        return KnowledgeBaseActivationDecisionResponse(
            build_id=build.build_id,
            current_primary_build_id=primary.build_id,
            decision="keep_as_active_branch",
            can_activate=True,
            should_replace_primary=False,
            reason="Build is ready but comparison to current primary is unavailable.",
            compare_to_primary=None,
            warnings=warnings,
        )
    if compare.recommendation in {"primary_superset", "primary_equivalent"}:
        return KnowledgeBaseActivationDecisionResponse(
            build_id=build.build_id,
            current_primary_build_id=primary.build_id,
            decision="activate_as_primary",
            can_activate=True,
            should_replace_primary=True,
            reason="Build covers the current primary scope and can replace it as primary.",
            compare_to_primary=compare,
            warnings=compare.warnings,
        )
    if compare.recommendation == "pause_and_debug":
        return KnowledgeBaseActivationDecisionResponse(
            build_id=build.build_id,
            current_primary_build_id=primary.build_id,
            decision="pause_and_debug",
            can_activate=False,
            should_replace_primary=False,
            reason="Build has quality, failure, or EV warnings and should not replace primary.",
            compare_to_primary=compare,
            warnings=compare.warnings,
        )
    warnings.extend(compare.warnings)
    return KnowledgeBaseActivationDecisionResponse(
        build_id=build.build_id,
        current_primary_build_id=primary.build_id,
        decision="keep_as_active_branch",
        can_activate=True,
        should_replace_primary=False,
        reason="Build is ready, but it does not cover the current primary. Keep it as an active coverage branch.",
        compare_to_primary=compare,
        warnings=warnings,
    )


def _list_kb_branches(db: Session) -> List[KnowledgeBaseBranchRead]:
    branches: list[KnowledgeBaseBranchRead] = []
    for build in list_knowledge_base_builds(db):
        branch = _branch_for_build(db, build)
        if branch is not None:
            branches.append(branch)
    branches.sort(key=lambda item: (0 if item.is_primary else 1, 0 if item.is_ready else 1, item.branch_key))
    return branches


def _resolve_solution_branch(db: Session, solution) -> Optional[KnowledgeBaseBranchRead]:
    if solution is None:
        return None
    candidates: list[tuple[KnowledgeBaseBranchRead, object]] = []
    for build in list_knowledge_base_builds(db):
        if build.is_archived or build.config_id != solution.config_id or not build.pack_id:
            continue
        if not any(item.spot_id == solution.spot_id for item in list_spot_pack_items(db, build.pack_id)):
            continue
        branch = _branch_for_build(db, build)
        if branch is not None:
            candidates.append((branch, build))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (0 if item[0].is_primary else 1, 0 if item[0].is_ready else 1, -item[1].updated_at.timestamp()))
    return candidates[0][0]


def _build_kb_branch_match_preview(db: Session, payload: RealAnswerRequest) -> KnowledgeBaseBranchMatchPreviewResponse:
    unsupported_reason = _real_answer_unsupported_reason(payload.situation)
    if unsupported_reason:
        return KnowledgeBaseBranchMatchPreviewResponse(
            status="unsupported_spot",
            missing_reason=unsupported_reason,
            recommended_next_action="unsupported",
        )
    spot = create_or_get_spot_definition(db, payload.situation)
    config = create_or_get_solver_config_version(db, payload.settings, payload.config_name, payload.solver_kind, payload.solver_version)
    solution = _best_ready_solution_for_spot(db, spot.spot_id, config, _archived_only_solution_ids(db))
    branch = _resolve_solution_branch(db, solution) if solution else None
    if branch is not None:
        return KnowledgeBaseBranchMatchPreviewResponse(
            spot_id=spot.spot_id,
            status="exact_match",
            matched_branch=branch,
            candidate_branches=[branch],
            recommended_next_action="use_real_answer",
        )

    queued_solution = get_solution_record(db, build_solution_id(spot.spot_id, config.config_id))
    if queued_solution is not None and queued_solution.status in {"queued", "running"}:
        candidates = _candidate_branches_for_situation(db, payload.situation, exact_shape=True)
        return KnowledgeBaseBranchMatchPreviewResponse(
            spot_id=spot.spot_id,
            status="queued_or_unsolved",
            candidate_branches=candidates,
            missing_reason=f"Exact solution is currently {queued_solution.status}.",
            recommended_next_action="queue_exact_solve",
        )

    exact_shape = _candidate_branches_for_situation(db, payload.situation, exact_shape=True)
    if exact_shape:
        return KnowledgeBaseBranchMatchPreviewResponse(
            spot_id=spot.spot_id,
            status="queued_or_unsolved",
            candidate_branches=exact_shape,
            missing_reason="Exact branch exists, but this specific board/hand is not solved.",
            recommended_next_action="queue_exact_solve",
        )

    similar = _candidate_branches_for_situation(db, payload.situation, exact_shape=False)
    if similar:
        return KnowledgeBaseBranchMatchPreviewResponse(
            spot_id=spot.spot_id,
            status="similar_branch_available",
            candidate_branches=similar,
            missing_reason="No exact branch exists for this stack/action shape, but a nearby branch is available.",
            recommended_next_action="use_similar_with_warning",
        )

    return KnowledgeBaseBranchMatchPreviewResponse(
        spot_id=spot.spot_id,
        status="missing_branch",
        candidate_branches=[],
        missing_reason="No ready branch matches this spot shape.",
        recommended_next_action="create_branch_candidate",
    )


def _build_kb_spot_route_decision(db: Session, payload: RealAnswerRequest) -> KnowledgeBaseSpotRouteDecisionResponse:
    preview = _build_kb_branch_match_preview(db, payload)
    branch = preview.matched_branch or (preview.candidate_branches[0] if preview.candidate_branches else None)
    candidate_branch = _branch_candidate_draft_for_situation(payload.situation)

    if preview.status == "unsupported_spot":
        return KnowledgeBaseSpotRouteDecisionResponse(
            spot_id=preview.spot_id,
            route="unsupported",
            confidence="none",
            primary_action="show_unsupported",
            secondary_actions=[],
            reason=preview.missing_reason or "This spot is outside the currently supported solver scope.",
            can_answer_now=False,
            should_queue=False,
            should_create_branch=False,
            preview=preview,
            branch=None,
            candidate_branch=candidate_branch,
        )

    if preview.status == "exact_match" and preview.matched_branch is not None:
        route = "use_exact_answer" if preview.matched_branch.is_primary else "use_active_branch_answer"
        reason = (
            f"Exact solved spot exists in primary branch {preview.matched_branch.branch_key}."
            if preview.matched_branch.is_primary
            else f"Exact solved spot exists in active branch {preview.matched_branch.branch_key}."
        )
        return KnowledgeBaseSpotRouteDecisionResponse(
            spot_id=preview.spot_id,
            route=route,
            confidence="high" if preview.matched_branch.is_primary else "medium",
            primary_action="get_real_answer",
            secondary_actions=["open_branch", "queue_exact_solve"],
            reason=reason,
            can_answer_now=True,
            should_queue=False,
            should_create_branch=False,
            preview=preview,
            branch=preview.matched_branch,
            candidate_branch=candidate_branch,
        )

    if preview.status == "queued_or_unsolved":
        job = None
        if payload.auto_queue:
            job = create_solve_job(db, payload.situation, payload.solver_kind, payload.settings)
        return KnowledgeBaseSpotRouteDecisionResponse(
            spot_id=preview.spot_id,
            route="queue_exact_solve",
            confidence="none",
            primary_action="queue_exact_solve",
            secondary_actions=["open_branch"] if branch else [],
            reason=preview.missing_reason or "Exact branch shape exists, but this spot needs an exact solve.",
            can_answer_now=False,
            should_queue=True,
            should_create_branch=False,
            preview=preview,
            branch=branch,
            candidate_branch=candidate_branch,
            job_id=job.id if job else None,
            job=_solve_job_read(job) if job else None,
        )

    if preview.status == "similar_branch_available":
        return KnowledgeBaseSpotRouteDecisionResponse(
            spot_id=preview.spot_id,
            route="use_similar_with_warning",
            confidence="medium",
            primary_action="get_real_answer",
            secondary_actions=["queue_exact_solve", "create_branch_candidate"],
            reason=preview.missing_reason or "No exact branch exists, but a similar solved branch is available.",
            can_answer_now=True,
            should_queue=bool(payload.queue_if_similar),
            should_create_branch=False,
            preview=preview,
            branch=branch,
            candidate_branch=candidate_branch,
        )

    return KnowledgeBaseSpotRouteDecisionResponse(
        spot_id=preview.spot_id,
        route="create_branch_candidate",
        confidence="none",
        primary_action="create_branch_candidate",
        secondary_actions=["queue_exact_solve"],
        reason=preview.missing_reason or "No ready branch matches this spot shape.",
        can_answer_now=False,
        should_queue=False,
        should_create_branch=True,
        preview=preview,
        branch=None,
        candidate_branch=candidate_branch,
    )


def _run_kb_spot_route_action(db: Session, payload: KnowledgeBaseSpotRouteActionRequest) -> KnowledgeBaseSpotRouteActionResponse:
    decision_payload = _route_action_decision_payload(payload)
    decision = _build_kb_spot_route_decision(db, decision_payload)
    allowed_actions = _allowed_route_actions(decision)
    if payload.action not in allowed_actions:
        return KnowledgeBaseSpotRouteActionResponse(
            action=payload.action,
            status="blocked",
            message=f"Action {payload.action} is blocked for route {decision.route}.",
            decision=decision,
            candidate_branch=decision.candidate_branch,
        )

    if payload.action == "show_unsupported":
        return KnowledgeBaseSpotRouteActionResponse(
            action=payload.action,
            status="blocked" if decision.route != "unsupported" else "done",
            message=decision.reason,
            decision=decision,
            candidate_branch=decision.candidate_branch,
        )

    if payload.action == "create_branch_candidate":
        saved = _save_kb_branch_candidate(
            db,
            KnowledgeBaseBranchCandidateCreateRequest(
                situation=payload.situation,
                candidate_branch=decision.candidate_branch,
                source_spot_id=decision.spot_id,
                reason=decision.reason,
                priority=50,
                status="planned",
            ),
        )
        return KnowledgeBaseSpotRouteActionResponse(
            action=payload.action,
            status="done",
            message=saved.message,
            decision=decision,
            candidate_branch=decision.candidate_branch,
            saved_candidate=saved.candidate,
        )

    if payload.action == "queue_exact_solve":
        job = create_solve_job(db, payload.situation, payload.solver_kind, payload.settings)
        return KnowledgeBaseSpotRouteActionResponse(
            action=payload.action,
            status="queued",
            message="Exact solve job queued.",
            decision=decision,
            job=_solve_job_read(job),
            candidate_branch=decision.candidate_branch,
        )

    answer_payload = _route_action_real_answer_payload(payload, allow_similar=payload.action == "use_similar_with_warning")
    answer = real_answer(answer_payload, db)
    return KnowledgeBaseSpotRouteActionResponse(
        action=payload.action,
        status="done",
        message=answer.message,
        decision=decision,
        answer=answer,
        job=answer.job,
        candidate_branch=decision.candidate_branch,
    )


def _route_action_decision_payload(payload: KnowledgeBaseSpotRouteActionRequest) -> RealAnswerRequest:
    return RealAnswerRequest(
        situation=payload.situation,
        settings=payload.settings,
        solver_kind=payload.solver_kind,
        solver_version=payload.solver_version,
        config_name=payload.config_name,
        auto_queue=False,
        allow_mock_fallback=False,
        allow_similar=payload.allow_similar,
        queue_if_similar=False,
        min_similarity=payload.min_similarity,
    )


def _route_action_real_answer_payload(payload: KnowledgeBaseSpotRouteActionRequest, allow_similar: bool) -> RealAnswerRequest:
    return RealAnswerRequest(
        situation=payload.situation,
        settings=payload.settings,
        solver_kind=payload.solver_kind,
        solver_version=payload.solver_version,
        config_name=payload.config_name,
        auto_queue=False,
        allow_mock_fallback=False,
        allow_similar=allow_similar,
        queue_if_similar=False,
        min_similarity=payload.min_similarity,
    )


def _allowed_route_actions(decision: KnowledgeBaseSpotRouteDecisionResponse) -> set[str]:
    if decision.route in {"use_exact_answer", "use_active_branch_answer"}:
        return {"get_real_answer", "queue_exact_solve"}
    if decision.route == "queue_exact_solve":
        return {"queue_exact_solve"}
    if decision.route == "use_similar_with_warning":
        return {"use_similar_with_warning", "queue_exact_solve", "create_branch_candidate"}
    if decision.route == "create_branch_candidate":
        return {"create_branch_candidate", "queue_exact_solve"}
    if decision.route == "unsupported":
        return {"show_unsupported"}
    return set()


def _save_kb_branch_candidate(db: Session, payload: KnowledgeBaseBranchCandidateCreateRequest) -> KnowledgeBaseBranchCandidateCreateResponse:
    if payload.candidate_branch is None and payload.situation is None:
        raise HTTPException(status_code=422, detail="Either situation or candidate_branch is required")
    draft = payload.candidate_branch or _branch_candidate_draft_for_situation(payload.situation)
    source_spot_id = payload.source_spot_id
    if source_spot_id is None and payload.situation is not None:
        source_spot_id = create_or_get_spot_definition(db, payload.situation).spot_id

    existing = find_existing_branch_candidate(
        db,
        draft.position_family,
        draft.street,
        draft.stack_depth,
        draft.action_line,
    )
    if existing is not None:
        return KnowledgeBaseBranchCandidateCreateResponse(
            candidate=KnowledgeBaseBranchCandidateRead.model_validate(existing),
            created=False,
            message="Branch candidate already exists in expansion backlog.",
        )

    candidate = create_branch_candidate(
        db,
        candidate_id=f"kbc_{uuid.uuid4().hex[:16]}",
        source_spot_id=source_spot_id,
        position_family=draft.position_family,
        street=draft.street,
        stack_depth=draft.stack_depth,
        action_line=draft.action_line,
        recommended_scope_name=draft.recommended_scope_name,
        reason=payload.reason,
        priority=payload.priority,
        status=payload.status,
    )
    return KnowledgeBaseBranchCandidateCreateResponse(
        candidate=KnowledgeBaseBranchCandidateRead.model_validate(candidate),
        created=True,
        message="Branch candidate saved to expansion backlog.",
    )


def _build_kb_candidate_plan_queue(db: Session, payload: KnowledgeBaseCandidatePlanQueueRequest) -> KnowledgeBaseCandidatePlanQueueResponse:
    items: list[KnowledgeBaseCandidatePlanQueueItem] = []
    warnings: list[str] = []
    candidates = list_branch_candidates(db)
    for candidate in candidates:
        if candidate.status == "rejected" and not payload.include_rejected:
            continue
        if candidate.status == "promoted" and not payload.include_promoted:
            continue
        items.append(_candidate_plan_queue_item(db, candidate, payload.config_id))

    order = {"ready": 0, "blocked": 1, "needs_plan": 2, "already_promoted": 3}
    items.sort(
        key=lambda item: (
            order[item.readiness],
            -item.candidate.priority,
            -item.candidate.updated_at.timestamp(),
        )
    )
    items = items[: payload.limit]
    return KnowledgeBaseCandidatePlanQueueResponse(
        items=items,
        ready_count=len([item for item in items if item.readiness == "ready"]),
        blocked_count=len([item for item in items if item.readiness == "blocked"]),
        needs_plan_count=len([item for item in items if item.readiness == "needs_plan"]),
        already_promoted_count=len([item for item in items if item.readiness == "already_promoted"]),
        warnings=warnings,
    )


def _candidate_plan_queue_item(db: Session, candidate, config_id: str) -> KnowledgeBaseCandidatePlanQueueItem:
    candidate_read = KnowledgeBaseBranchCandidateRead.model_validate(candidate)
    if candidate.status == "promoted":
        if candidate.promoted_build_id:
            return KnowledgeBaseCandidatePlanQueueItem(
                candidate=candidate_read,
                readiness="already_promoted",
                recommended_action="run_build",
                estimated_spots=0,
                can_promote=False,
                warnings=[],
                reason="Candidate is already promoted; continue with build workflow.",
            )
        return KnowledgeBaseCandidatePlanQueueItem(
            candidate=candidate_read,
            readiness="blocked",
            recommended_action="inspect",
            estimated_spots=0,
            can_promote=False,
            warnings=["Candidate is promoted but has no promoted_build_id."],
            reason="Promoted candidate is missing a build link.",
        )
    if candidate.status == "rejected":
        return KnowledgeBaseCandidatePlanQueueItem(
            candidate=candidate_read,
            readiness="blocked",
            recommended_action="inspect",
            estimated_spots=0,
            can_promote=False,
            warnings=["Candidate is rejected."],
            reason="Rejected candidates cannot be promoted.",
        )
    has_plan = bool(candidate.promotion_preset_id or candidate.promotion_overrides)
    if not has_plan:
        return KnowledgeBaseCandidatePlanQueueItem(
            candidate=candidate_read,
            readiness="needs_plan",
            recommended_action="save_plan",
            estimated_spots=0,
            can_promote=False,
            warnings=[],
            reason="Candidate needs a saved promotion plan before queueing.",
        )
    preview = _build_kb_candidate_promotion_preview(db, candidate, config_id)
    estimated_spots = preview.preview.quality.total_spots if preview.preview is not None else 0
    if preview.can_promote and estimated_spots > 0:
        return KnowledgeBaseCandidatePlanQueueItem(
            candidate=candidate_read,
            readiness="ready",
            recommended_action="promote",
            estimated_spots=estimated_spots,
            can_promote=True,
            warnings=preview.warnings,
            reason="Saved promotion plan is promotable.",
        )
    return KnowledgeBaseCandidatePlanQueueItem(
        candidate=candidate_read,
        readiness="blocked",
        recommended_action="inspect",
        estimated_spots=estimated_spots,
        can_promote=False,
        warnings=preview.warnings or ["Saved promotion plan is not promotable."],
        reason="Saved promotion plan is blocked by preview validation.",
    )


def _audit_kb_candidate_plan_queue(db: Session, payload: KnowledgeBaseCandidatePlanQueueAuditRequest) -> KnowledgeBaseCandidatePlanQueueAuditResponse:
    queue = _build_kb_candidate_plan_queue(
        db,
        KnowledgeBaseCandidatePlanQueueRequest(
            config_id=payload.config_id,
            include_promoted=payload.include_promoted or payload.intended_action == "run_promoted_smoke",
            include_rejected=payload.include_rejected,
            limit=payload.limit,
        ),
    )
    checks: list[KnowledgeBaseCandidatePlanQueueAuditCheck] = []
    target_readiness = "already_promoted" if payload.intended_action == "run_promoted_smoke" else "ready"
    target_items = [item for item in queue.items if item.readiness == target_readiness]
    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="has_target_items",
            status="ok" if target_items else "blocked",
            message=f"Target {target_readiness} candidates: {len(target_items)}.",
            affected_candidate_ids=[item.candidate.candidate_id for item in target_items],
        )
    )

    blocked_items = [item for item in queue.items if item.readiness == "blocked"]
    too_many_blocked = payload.intended_action == "promote_ready" and len(blocked_items) > max(3, len(target_items))
    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="no_blocked_candidates",
            status="blocked" if too_many_blocked else ("warning" if blocked_items else "ok"),
            message=f"Blocked candidates in queue: {len(blocked_items)}.",
            affected_candidate_ids=[item.candidate.candidate_id for item in blocked_items],
        )
    )

    rejected_items = [item for item in queue.items if item.candidate.status == "rejected"]
    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="no_rejected_included",
            status="blocked" if payload.include_rejected and rejected_items else "ok",
            message=f"Rejected candidates included: {len(rejected_items)}.",
            affected_candidate_ids=[item.candidate.candidate_id for item in rejected_items],
        )
    )

    shape_map: dict[tuple[str, str, str, str], list[str]] = {}
    for item in target_items:
        shape = (item.candidate.position_family, item.candidate.street, item.candidate.stack_depth, item.candidate.action_line)
        shape_map.setdefault(shape, []).append(item.candidate.candidate_id)
    duplicate_ids = sorted({candidate_id for ids in shape_map.values() if len(ids) > 1 for candidate_id in ids})
    if not duplicate_ids:
        ready_shapes = [
            (item.candidate.position_family, item.candidate.street, item.candidate.stack_depth, item.candidate.action_line)
            for item in queue.items
            if item.readiness == "ready"
        ]
        if len(ready_shapes) != len(set(ready_shapes)):
            duplicate_ids = [item.candidate.candidate_id for item in queue.items if item.readiness == "ready"]
    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="no_duplicate_branch_shapes",
            status="warning" if duplicate_ids else "ok",
            message=f"Duplicate ready branch shapes: {len(duplicate_ids)} candidates.",
            affected_candidate_ids=duplicate_ids,
        )
    )

    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="bulk_limit_safe",
            status="warning" if payload.intended_action != "preview_ready" and payload.limit > 5 else "ok",
            message=f"Bulk limit is {payload.limit}.",
        )
    )

    promoted_conflicts = [item for item in target_items if item.candidate.promoted_build_id and item.readiness == "ready"]
    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="promoted_conflicts",
            status="blocked" if promoted_conflicts else "ok",
            message=f"Ready candidates with promoted build id: {len(promoted_conflicts)}.",
            affected_candidate_ids=[item.candidate.candidate_id for item in promoted_conflicts],
        )
    )

    missing_plan = [
        item
        for item in target_items
        if not item.candidate.promotion_preset_id and not item.candidate.promotion_overrides
    ]
    checks.append(
        KnowledgeBaseCandidatePlanQueueAuditCheck(
            name="saved_plan_present",
            status="blocked" if missing_plan else "ok",
            message=f"Target candidates without saved plan: {len(missing_plan)}.",
            affected_candidate_ids=[item.candidate.candidate_id for item in missing_plan],
        )
    )

    status = "ok"
    if any(check.status == "blocked" for check in checks):
        status = "blocked"
    elif any(check.status == "warning" for check in checks):
        status = "warning"
    recommendation = {
        "ok": "Bulk action is safe to run.",
        "warning": "Bulk action can run, but review warnings first.",
        "blocked": "Bulk action is blocked until candidate plan issues are fixed.",
    }[status]
    audit_token = None
    audit_token_expires_at = None
    approval = None
    if status != "blocked":
        audit_token = f"kba_{uuid.uuid4().hex}"
        audit_token_expires_at = datetime.utcnow() + timedelta(minutes=AUDIT_TOKEN_TTL_MINUTES)
        approval = create_candidate_audit_approval(
            db,
            token=audit_token,
            config_id=payload.config_id,
            intended_action=payload.intended_action,
            include_promoted=payload.include_promoted or payload.intended_action == "run_promoted_smoke",
            include_rejected=payload.include_rejected,
            limit=payload.limit,
            status=status,
            can_run_bulk=True,
            queue_fingerprint=_candidate_plan_queue_fingerprint(queue),
            candidate_ids=[item.candidate.candidate_id for item in queue.items],
            check_statuses={check.name: check.status for check in checks},
            queue_snapshot=_candidate_plan_queue_snapshot(queue),
            expires_at=audit_token_expires_at,
        )
    response = KnowledgeBaseCandidatePlanQueueAuditResponse(
        status=status,
        intended_action=payload.intended_action,
        can_run_bulk=status != "blocked",
        recommendation=recommendation,
        queue=queue,
        checks=checks,
        audit_token=audit_token,
        audit_token_expires_at=audit_token_expires_at,
    )
    _record_kb_event(
        db,
        "candidate_plan_queue_audit",
        status=status,
        message=recommendation,
        metadata={
            "status": status,
            "intended_action": payload.intended_action,
            "ready_count": queue.ready_count,
            "blocked_count": queue.blocked_count,
            "needs_plan_count": queue.needs_plan_count,
            "already_promoted_count": queue.already_promoted_count,
            "checks": {check.name: check.status for check in checks},
            "approval_id": approval.id if approval else None,
            "approval_token": audit_token,
            "audit_token_expires_at": audit_token_expires_at.isoformat() if audit_token_expires_at else None,
        },
    )
    return response


def _run_kb_candidate_plan_queue_bulk_action(db: Session, payload: KnowledgeBaseCandidatePlanQueueBulkActionRequest) -> KnowledgeBaseCandidatePlanQueueBulkActionResponse:
    queue = _build_kb_candidate_plan_queue(
        db,
        KnowledgeBaseCandidatePlanQueueRequest(
            config_id=payload.config_id,
            include_promoted=payload.include_promoted or payload.action == "run_promoted_smoke",
            include_rejected=False,
            limit=payload.limit,
        ),
    )
    audit_approval = None
    if payload.action != "preview_ready":
        audit_approval = _validate_candidate_plan_queue_audit_token(db, payload, queue)
    target_readiness = "already_promoted" if payload.action == "run_promoted_smoke" else "ready"
    target_items = [item for item in queue.items if item.readiness == target_readiness][: payload.limit]
    results: list[KnowledgeBaseCandidatePlanQueueBulkActionItem] = []
    dry_run = payload.action == "preview_ready"
    for queue_item in target_items:
        candidate = get_branch_candidate(db, queue_item.candidate.candidate_id)
        if candidate is None:
            results.append(
                KnowledgeBaseCandidatePlanQueueBulkActionItem(
                    candidate=queue_item.candidate,
                    action=payload.action,
                    status="failed",
                    message="Candidate disappeared before bulk action.",
                    warnings=["Branch candidate not found."],
                )
            )
            if payload.stop_on_error:
                break
            continue
        try:
            if payload.action == "preview_ready":
                results.append(
                    KnowledgeBaseCandidatePlanQueueBulkActionItem(
                        candidate=KnowledgeBaseBranchCandidateRead.model_validate(candidate),
                        action=payload.action,
                        status="planned",
                        build_id=candidate.promoted_build_id,
                        message="Candidate would be promoted by bulk action.",
                        warnings=queue_item.warnings,
                    )
                )
            elif payload.action == "promote_ready":
                result = _promote_kb_branch_candidate(
                    db,
                    candidate,
                    KnowledgeBaseBranchCandidatePromoteRequest(config_id=payload.config_id, auto_run=False, max_items=5),
                )
                results.append(
                    KnowledgeBaseCandidatePlanQueueBulkActionItem(
                        candidate=result.candidate,
                        action=payload.action,
                        status="done" if result.created else "skipped",
                        build_id=result.build.build.build_id,
                        message=result.message,
                        warnings=result.preview.warnings,
                    )
                )
            else:
                build = _candidate_promoted_build_or_400(db, candidate)
                summary = run_knowledge_base_build(
                    build.build_id,
                    KnowledgeBaseBuildRunRequest(max_items=1, retry_failed=False, stop_on_error=True),
                    db,
                )
                refreshed = get_branch_candidate(db, candidate.candidate_id) or candidate
                results.append(
                    KnowledgeBaseCandidatePlanQueueBulkActionItem(
                        candidate=KnowledgeBaseBranchCandidateRead.model_validate(refreshed),
                        action=payload.action,
                        status="done",
                        build_id=summary.build.build_id,
                        message=f"Smoke run started for build {summary.build.build_id}.",
                        warnings=[],
                    )
                )
        except Exception as exc:
            results.append(
                KnowledgeBaseCandidatePlanQueueBulkActionItem(
                    candidate=KnowledgeBaseBranchCandidateRead.model_validate(candidate),
                    action=payload.action,
                    status="failed",
                    build_id=candidate.promoted_build_id,
                    message=str(exc),
                    warnings=[str(exc)],
                )
            )
            if payload.stop_on_error:
                break

    done_count = len([item for item in results if item.status == "done"])
    skipped_count = len([item for item in results if item.status == "skipped"])
    failed_count = len([item for item in results if item.status == "failed"])
    response = KnowledgeBaseCandidatePlanQueueBulkActionResponse(
        action=payload.action,
        dry_run=dry_run,
        requested_limit=payload.limit,
        processed_count=len(results),
        done_count=done_count,
        skipped_count=skipped_count,
        failed_count=failed_count,
        items=results,
        warnings=[] if results else [f"No {target_readiness} candidates found for bulk action."],
    )
    _record_kb_event(
        db,
        _candidate_bulk_event_type(payload.action),
        status="planned" if dry_run else ("failed" if failed_count else "ok"),
        message=f"Candidate bulk action {payload.action}: processed {response.processed_count}, done {done_count}, failed {failed_count}.",
        metadata={
            "action": payload.action,
            "processed_count": response.processed_count,
            "done_count": done_count,
            "skipped_count": skipped_count,
            "failed_count": failed_count,
            "candidate_ids": [item.candidate.candidate_id for item in results],
            "build_ids": [item.build_id for item in results if item.build_id],
            "audit_token": payload.audit_token,
            "audit_approval_id": audit_approval.id if audit_approval else None,
            "audit_approval_used": bool(audit_approval),
        },
    )
    return response


def _candidate_bulk_event_type(action: str) -> str:
    return {
        "preview_ready": "candidate_bulk_preview",
        "promote_ready": "candidate_bulk_promote",
        "run_promoted_smoke": "candidate_bulk_smoke",
    }[action]


def _candidate_plan_queue_fingerprint(queue: KnowledgeBaseCandidatePlanQueueResponse) -> str:
    payload = [
        {
            "candidate_id": item.candidate.candidate_id,
            "readiness": item.readiness,
            "promoted_build_id": item.candidate.promoted_build_id,
            "promotion_preset_id": item.candidate.promotion_preset_id,
            "updated_at": item.candidate.updated_at.isoformat(),
        }
        for item in queue.items
    ]
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _candidate_plan_queue_snapshot(queue: KnowledgeBaseCandidatePlanQueueResponse) -> Dict[str, object]:
    return {
        "items": [
            {
                "candidate_id": item.candidate.candidate_id,
                "readiness": item.readiness,
                "recommended_action": item.recommended_action,
                "promotion_preset_id": item.candidate.promotion_preset_id,
                "promoted_build_id": item.candidate.promoted_build_id,
                "updated_at": item.candidate.updated_at.isoformat(),
                "estimated_spots": item.estimated_spots,
                "warnings": item.warnings,
            }
            for item in queue.items
        ]
    }


def _build_candidate_audit_approval_detail(approval, events: List[object], current_queue: KnowledgeBaseCandidatePlanQueueResponse) -> KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse:
    related_events = [KnowledgeBaseEventRead.model_validate(event) for event in events]
    bulk_event_rows = [event for event in events if event.event_type.startswith("candidate_bulk_")]
    bulk_events = [KnowledgeBaseEventRead.model_validate(event) for event in bulk_event_rows]
    candidate_ids = set(approval.candidate_ids)
    build_ids: set[str] = set()
    messages: list[str] = []
    for event in events:
        metadata = _event_metadata(event)
        for candidate_id in metadata.get("candidate_ids", []) if isinstance(metadata.get("candidate_ids"), list) else []:
            if isinstance(candidate_id, str):
                candidate_ids.add(candidate_id)
        for build_id in metadata.get("build_ids", []) if isinstance(metadata.get("build_ids"), list) else []:
            if isinstance(build_id, str):
                build_ids.add(build_id)
        if event.build_id:
            build_ids.add(event.build_id)
        if event.related_build_id:
            build_ids.add(event.related_build_id)
        if event.message:
            messages.append(event.message)
    current_fingerprint = _candidate_plan_queue_fingerprint(current_queue)
    queue_diff = _candidate_audit_queue_diff(approval, current_queue)
    return KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse(
        approval=KnowledgeBaseCandidatePlanQueueAuditApprovalRead.model_validate(approval),
        related_events=related_events,
        bulk_events=bulk_events,
        candidate_ids=sorted(candidate_ids),
        build_ids=sorted(build_ids),
        messages=messages,
        queue_diff=queue_diff,
        queue_changed=current_fingerprint != approval.queue_fingerprint,
        current_queue_fingerprint=current_fingerprint,
    )


def _candidate_audit_queue_diff(approval, current_queue: KnowledgeBaseCandidatePlanQueueResponse) -> List[KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem]:
    before_items = approval.queue_snapshot.get("items", []) if isinstance(approval.queue_snapshot, dict) else []
    if not before_items:
        before_items = [{"candidate_id": candidate_id} for candidate_id in approval.candidate_ids]
    before_by_id = {str(item.get("candidate_id")): item for item in before_items if item.get("candidate_id")}
    after_snapshot = _candidate_plan_queue_snapshot(current_queue)
    after_by_id = {str(item.get("candidate_id")): item for item in after_snapshot.get("items", []) if item.get("candidate_id")}
    diff: list[KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem] = []
    for candidate_id in sorted(set(before_by_id) | set(after_by_id)):
        before = before_by_id.get(candidate_id, {})
        after = after_by_id.get(candidate_id, {})
        if not before:
            change_type = "added"
            message = "Candidate was added after audit."
        elif not after:
            change_type = "removed"
            message = "Candidate is no longer in the current queue."
        elif before.get("readiness") != after.get("readiness"):
            change_type = "readiness_changed"
            message = f"Readiness changed from {before.get('readiness', '-')} to {after.get('readiness', '-')}."
        elif before.get("promoted_build_id") != after.get("promoted_build_id"):
            change_type = "build_changed"
            message = "Promoted build link changed after audit."
        elif before.get("updated_at") != after.get("updated_at") or before.get("promotion_preset_id") != after.get("promotion_preset_id"):
            change_type = "updated"
            message = "Candidate plan or timestamp changed after audit."
        else:
            change_type = "unchanged"
            message = "Candidate queue item is unchanged."
        if "readiness" not in before and before:
            message = "Approval has limited snapshot data for this candidate."
        diff.append(
            KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem(
                candidate_id=candidate_id,
                change_type=change_type,
                before=before,
                after=after,
                message=message,
            )
        )
    return diff


def _event_metadata(event) -> Dict[str, object]:
    try:
        value = json.loads(event.metadata_json or "{}")
        return value if isinstance(value, dict) else {}
    except (TypeError, json.JSONDecodeError):
        return {}


def _validate_candidate_plan_queue_audit_token(
    db: Session,
    payload: KnowledgeBaseCandidatePlanQueueBulkActionRequest,
    queue: KnowledgeBaseCandidatePlanQueueResponse,
) -> object:
    if not payload.audit_token:
        raise HTTPException(status_code=403, detail="Audit token is required for this bulk action")
    approval = get_candidate_audit_approval_by_token(db, payload.audit_token)
    if approval is None:
        raise HTTPException(status_code=403, detail="Audit token is missing, expired, or already used")
    if approval.used_at is not None:
        raise HTTPException(status_code=403, detail="Audit token is missing, expired, or already used")
    if approval.expires_at <= datetime.utcnow():
        raise HTTPException(status_code=403, detail="Audit token expired")
    if approval.intended_action != payload.action:
        raise HTTPException(status_code=403, detail="Audit token action does not match bulk action")
    if approval.config_id != payload.config_id:
        raise HTTPException(status_code=403, detail="Audit token config does not match bulk action")
    if payload.limit > int(approval.limit):
        raise HTTPException(status_code=403, detail="Bulk limit exceeds audited limit")
    expected_include_promoted = bool(approval.include_promoted)
    actual_include_promoted = payload.include_promoted or payload.action == "run_promoted_smoke"
    if actual_include_promoted != expected_include_promoted:
        raise HTTPException(status_code=403, detail="Audit token include_promoted flag does not match")
    if approval.status == "blocked" or not approval.can_run_bulk:
        raise HTTPException(status_code=403, detail="Audit token is not approved for bulk action")
    if approval.queue_fingerprint != _candidate_plan_queue_fingerprint(queue):
        raise HTTPException(status_code=403, detail="Candidate plan queue changed after audit")
    return mark_candidate_audit_approval_used(db, approval)


def _build_kb_candidate_promotion_preview(
    db: Session,
    candidate,
    config_id: str,
    overrides: Optional[KnowledgeBaseBranchCandidatePromotionOverrides] = None,
) -> KnowledgeBaseBranchCandidatePromotionPreviewResponse:
    warnings: list[str] = []
    candidate_read = KnowledgeBaseBranchCandidateRead.model_validate(candidate)
    if candidate.status == "rejected":
        warnings.append("Candidate is rejected and cannot be promoted.")
    if candidate.status == "promoted":
        warnings.append("Candidate is already promoted.")

    effective_overrides = _effective_candidate_promotion_overrides(candidate, overrides)
    request = _spot_pack_request_for_branch_candidate(candidate, config_id, warnings, effective_overrides)
    if request is None:
        return KnowledgeBaseBranchCandidatePromotionPreviewResponse(
            candidate=candidate_read,
            spot_pack_request=None,
            preview=None,
            can_promote=False,
            warnings=warnings,
        )

    try:
        request = _apply_range_profile_config(request, db)
        generated = generate_spot_pack(request)
    except ValueError as exc:
        warnings.append(str(exc))
        return KnowledgeBaseBranchCandidatePromotionPreviewResponse(
            candidate=candidate_read,
            spot_pack_request=request,
            preview=None,
            can_promote=False,
            warnings=warnings,
        )

    preview = _spot_pack_preview_from_generated(generated)
    total = preview.quality.total_spots
    if total == 0:
        warnings.append("Generated preview has zero spots.")
    if total > 100:
        warnings.append("Generated preview is large; promote in controlled chunks.")
    can_promote = candidate.status != "rejected" and total > 0 and preview.quality.batchable_count > 0
    return KnowledgeBaseBranchCandidatePromotionPreviewResponse(
        candidate=candidate_read,
        spot_pack_request=request,
        preview=preview,
        can_promote=can_promote,
        warnings=warnings,
    )


def _recommend_candidate_promotion_preset(db: Session, candidate, config_id: str) -> KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse:
    estimates: List[KnowledgeBaseBranchCandidatePromotionPresetEstimate] = []
    warnings: list[str] = []
    estimated_spots_by_preset: Dict[str, int] = {}
    for preset_id in PROMOTION_PRESETS:
        preview = _build_kb_candidate_promotion_preview(
            db,
            candidate,
            config_id,
            KnowledgeBaseBranchCandidatePromotionOverrides(preset_id=preset_id),
        )
        total_spots = preview.preview.quality.total_spots if preview.preview is not None else 0
        estimated_spots_by_preset[preset_id] = total_spots
        if preview.warnings:
            warnings.extend([f"{preset_id}: {warning}" for warning in preview.warnings])
        estimates.append(
            KnowledgeBaseBranchCandidatePromotionPresetEstimate(
                preset_id=preset_id,
                total_spots=total_spots,
                can_promote=preview.can_promote,
                warnings=preview.warnings,
            )
        )

    estimates_by_id = {estimate.preset_id: estimate for estimate in estimates}
    supported = any(estimate.can_promote for estimate in estimates)
    allowed: list[str] = []
    if supported and estimates_by_id.get("smoke") and estimates_by_id["smoke"].can_promote:
        allowed.append("smoke")
    if supported and estimates_by_id.get("small") and estimates_by_id["small"].can_promote:
        allowed.append("small")
    if supported and estimates_by_id.get("standard") and estimates_by_id["standard"].can_promote and estimates_by_id["standard"].total_spots <= 100:
        allowed.append("standard")

    promoted_build = get_knowledge_base_build(db, candidate.promoted_build_id) if candidate.promoted_build_id else None
    broad_ready = (
        candidate.status == "promoted"
        and promoted_build is not None
        and promoted_build.failed_count == 0
        and estimates_by_id.get("broad") is not None
        and estimates_by_id["broad"].can_promote
    )
    if broad_ready:
        allowed.append("broad")

    if candidate.status == "rejected":
        allowed = []
        reason = "Candidate is rejected, so no promotion preset is currently safe."
    elif not supported:
        reason = "Candidate is not supported by the current spot-pack generator."
    elif candidate.status != "promoted":
        reason = "New or unpromoted candidates should start with smoke before spending solver time."
    elif promoted_build is not None and promoted_build.failed_count > 0:
        reason = "Promoted candidate has failed items; inspect or retry failures before broadening coverage."
    elif broad_ready:
        reason = "Promoted candidate has no failed items, so broader coverage is available."
    else:
        reason = "Candidate can use controlled presets; keep broad blocked until a promoted build is healthy."

    recommended = None
    for candidate_preset in ["smoke", "small", "standard", "broad"]:
        if candidate_preset in allowed:
            recommended = candidate_preset
            break
    blocked = [preset_id for preset_id in PROMOTION_PRESETS if preset_id not in allowed]
    return KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse(
        candidate=KnowledgeBaseBranchCandidateRead.model_validate(candidate),
        saved_preset_id=candidate.promotion_preset_id,
        saved_overrides=candidate.promotion_overrides,
        recommended_preset_id=recommended,
        allowed_preset_ids=allowed,
        blocked_preset_ids=blocked,
        reason=reason,
        warnings=warnings,
        estimates=estimates,
        estimated_spots_by_preset=estimated_spots_by_preset,
    )


def _promote_kb_branch_candidate(db: Session, candidate, payload: KnowledgeBaseBranchCandidatePromoteRequest) -> KnowledgeBaseBranchCandidatePromotionResponse:
    preview = _build_kb_candidate_promotion_preview(db, candidate, payload.config_id, payload)
    if candidate.status == "promoted" and candidate.promoted_build_id:
        existing_build = get_knowledge_base_build(db, candidate.promoted_build_id)
        if existing_build is not None:
            return KnowledgeBaseBranchCandidatePromotionResponse(
                candidate=KnowledgeBaseBranchCandidateRead.model_validate(candidate),
                build=_build_kb_summary(db, existing_build),
                preview=preview,
                created=False,
                message="Candidate already promoted.",
            )
    if not preview.can_promote or preview.spot_pack_request is None:
        raise HTTPException(status_code=400, detail="Candidate cannot be promoted: " + "; ".join(preview.warnings or ["promotion preview is not promotable"]))

    params = preview.spot_pack_request.model_copy(update={"name": payload.name or preview.spot_pack_request.name})
    generated = generate_spot_pack(params)
    pack = create_or_get_spot_pack(db, params, generated)
    items = list_spot_pack_items(db, pack.pack_id)
    if not items:
        raise HTTPException(status_code=400, detail="Promotion generated no spot-pack items")
    batch = create_batch_solve_job(db, payload.name or params.name, [item.spot_id for item in items], pack.config_id, True)
    _requeue_archived_only_batch_items(db, batch.id)
    batch = get_batch_solve_job(db, batch.id)
    coverage = _calculate_kb_build_coverage(db, pack.pack_id, batch.id)
    build = create_knowledge_base_build(
        db,
        f"kb_{uuid.uuid4().hex[:16]}",
        f"candidate:{candidate.candidate_id}",
        payload.name or params.name,
        pack.config_id,
        pack.pack_id,
        batch.id,
        len(items),
        json.dumps(coverage, sort_keys=True, separators=(",", ":")),
    )
    updated_candidate = update_branch_candidate(db, candidate, status="promoted", promoted_build_id=build.build_id)
    _record_kb_event(
        db,
        "branch_candidate_promoted",
        build_id=build.build_id,
        status="ok",
        message=f"Branch candidate {candidate.candidate_id} promoted to KB build.",
        metadata={"candidate_id": candidate.candidate_id, "config_id": pack.config_id, "planned_count": len(items)},
    )
    if payload.auto_run:
        run_payload = KnowledgeBaseBuildRunRequest(max_items=payload.max_items, retry_failed=False, stop_on_error=False)
        run_knowledge_base_build(build.build_id, run_payload, db)
        refreshed = get_knowledge_base_build(db, build.build_id)
        if refreshed is not None:
            build = refreshed
    return KnowledgeBaseBranchCandidatePromotionResponse(
        candidate=KnowledgeBaseBranchCandidateRead.model_validate(updated_candidate),
        build=_build_kb_summary(db, build),
        preview=preview,
        created=True,
        message="Branch candidate promoted to KB build.",
    )


def _build_kb_candidate_build_status(db: Session, candidate, include_activation: bool = False) -> KnowledgeBaseBranchCandidateBuildStatusResponse:
    candidate_read = KnowledgeBaseBranchCandidateRead.model_validate(candidate)
    build = get_knowledge_base_build(db, candidate.promoted_build_id) if candidate.promoted_build_id else None
    if build is None:
        return KnowledgeBaseBranchCandidateBuildStatusResponse(
            candidate=candidate_read,
            build=None,
            readiness=None,
            activation_decision=None,
            events=[],
            next_action="promote_first",
            message="Candidate is not promoted yet. Promote it into a KB build first.",
        )
    summary = _build_kb_summary(db, build)
    readiness = _build_kb_readiness(db, build)
    activation = _build_kb_activation_decision(db, build) if include_activation or readiness.can_activate else None
    events = [
        KnowledgeBaseEventRead.model_validate(event)
        for event in list_knowledge_base_events(db, 100)
        if event.build_id == build.build_id
    ][:10]
    next_action, message = _candidate_build_next_action(summary, readiness, activation)
    return KnowledgeBaseBranchCandidateBuildStatusResponse(
        candidate=candidate_read,
        build=summary,
        readiness=readiness,
        activation_decision=activation,
        events=events,
        next_action=next_action,
        message=message,
    )


def _candidate_build_next_action(summary: KnowledgeBaseBuildSummary, readiness: KnowledgeBaseReadinessResponse, activation: Optional[KnowledgeBaseActivationDecisionResponse]) -> tuple[str, str]:
    build = summary.build
    if readiness.failed_count > 0 or readiness.recommendation == "pause_and_debug":
        return "inspect_failures", "Candidate build has failures or blocking quality issues. Inspect failures before continuing."
    if readiness.solved_count == 0:
        return "run_smoke", "Candidate build is created but not solved yet. Run a smoke solve first."
    if readiness.can_activate:
        if activation is not None:
            return "ready_for_activation", f"Candidate build is ready. Activation decision: {activation.decision}."
        return "request_activation_decision", "Candidate build is ready. Request activation decision."
    if readiness.can_continue or readiness.queued_count > 0:
        return "run_next_chunk", "Candidate build has passed the first run. Continue solving in controlled chunks."
    if build.status in {"completed", "warning"}:
        return "check_readiness", "Candidate build run is complete enough to review readiness and quality."
    return "run_next_chunk", "Continue candidate build solving."


def _candidate_build_run_payload(payload: KnowledgeBaseBranchCandidateBuildRunRequest) -> KnowledgeBaseBuildRunRequest:
    if payload.mode == "smoke":
        return KnowledgeBaseBuildRunRequest(max_items=payload.max_items or 1, retry_failed=False, stop_on_error=True)
    if payload.mode == "full":
        return KnowledgeBaseBuildRunRequest(max_items=payload.max_items or 200, retry_failed=True, stop_on_error=False)
    return KnowledgeBaseBuildRunRequest(max_items=payload.max_items or 10, retry_failed=True, stop_on_error=False)


def _candidate_promoted_build_or_400(db: Session, candidate):
    if not candidate.promoted_build_id:
        raise HTTPException(status_code=400, detail="Branch candidate is not promoted")
    build = get_knowledge_base_build(db, candidate.promoted_build_id)
    if build is None:
        raise HTTPException(status_code=400, detail="Promoted candidate build not found")
    return build


def _build_candidate_failures_response(db: Session, candidate, build) -> KnowledgeBaseBranchCandidateFailuresResponse:
    if build.batch_id is None:
        raise HTTPException(status_code=400, detail="Candidate build has no batch")
    failed_items = [item for item in list_batch_solve_items(db, build.batch_id) if item.status == "failed"]
    pack_items_by_spot = {item.spot_id: item for item in list_spot_pack_items(db, build.pack_id)} if build.pack_id else {}
    rows: list[KnowledgeBaseBranchCandidateFailureItem] = []
    for item in failed_items:
        pack_item = pack_items_by_spot.get(item.spot_id)
        board_cards: list[str] = []
        hero_cards: list[str] = []
        tags: dict[str, object] = {}
        if pack_item is not None:
            board_cards = json.loads(pack_item.board_cards_json or "[]")
            hero_cards = json.loads(pack_item.hero_cards_json or "[]")
            tags = json.loads(pack_item.tags_json or "{}")
        else:
            spot = get_spot_definition(db, item.spot_id)
            if spot is not None:
                situation = PokerSituation.model_validate_json(spot.situation_json)
                board_cards = situation.board_cards
                hero_cards = situation.hero_cards
        rows.append(
            KnowledgeBaseBranchCandidateFailureItem(
                batch_item_id=item.id,
                spot_id=item.spot_id,
                solution_id=item.solution_id,
                status=item.status,
                attempt_count=item.attempt_count or 0,
                error=item.error,
                board_cards=board_cards,
                hero_cards=hero_cards,
                tags=tags,
            )
        )
    recommendation = _candidate_failure_recommendation(rows)
    message = {
        "no_failures": "Candidate build has no failed items.",
        "retry_failed": "Retry failed candidate build items before continuing.",
        "inspect_solver_config": "Failures repeated several times. Inspect solver config before retrying.",
        "rebuild_candidate": "Many candidate items failed. Rebuild candidate parameters before continuing.",
    }[recommendation]
    return KnowledgeBaseBranchCandidateFailuresResponse(
        candidate=KnowledgeBaseBranchCandidateRead.model_validate(candidate),
        build=_build_kb_summary(db, build),
        failed_items=rows,
        failed_count=len(rows),
        recommendation=recommendation,
        message=message,
    )


def _candidate_failure_recommendation(items: List[KnowledgeBaseBranchCandidateFailureItem]) -> str:
    if not items:
        return "no_failures"
    if len(items) >= 10:
        return "rebuild_candidate"
    if max((item.attempt_count for item in items), default=0) >= 3:
        return "inspect_solver_config"
    return "retry_failed"


def _effective_candidate_promotion_overrides(candidate, overrides: Optional[KnowledgeBaseBranchCandidatePromotionOverrides]) -> Optional[KnowledgeBaseBranchCandidatePromotionOverrides]:
    if overrides is not None and _promotion_request_has_explicit_values(overrides):
        return overrides
    saved_values = dict(candidate.promotion_overrides or {})
    if candidate.promotion_preset_id:
        saved_values["preset_id"] = candidate.promotion_preset_id
    if not saved_values:
        return overrides
    return KnowledgeBaseBranchCandidatePromotionOverrides.model_validate(saved_values)


def _promotion_request_has_explicit_values(overrides: KnowledgeBaseBranchCandidatePromotionOverrides) -> bool:
    values = overrides.model_dump(exclude_unset=True, exclude_none=True)
    for key in ["config_id", "auto_run", "max_items"]:
        values.pop(key, None)
    return bool(values)


def _spot_pack_request_for_branch_candidate(
    candidate,
    config_id: str,
    warnings: list[str],
    overrides: Optional[KnowledgeBaseBranchCandidatePromotionOverrides] = None,
) -> Optional[SpotPackGenerateRequest]:
    supported_positions = {"BTN_vs_BB", "SB_vs_BB", "CO_vs_BTN", "BB_vs_UTG"}
    supported_streets = {"flop", "turn", "river"}
    if candidate.position_family not in supported_positions:
        warnings.append(f"Unsupported position family for current generator: {candidate.position_family}.")
        return None
    if candidate.street not in supported_streets:
        warnings.append(f"Unsupported street for current generator: {candidate.street}.")
        return None
    stack_text = str(candidate.stack_depth).replace("bb", "")
    try:
        stack_bb = float(stack_text)
    except ValueError:
        warnings.append(f"Unsupported stack depth: {candidate.stack_depth}.")
        return None
    known_action_lines = {"check_to_ip_single_raised_pot", "flop_cbet", "default"}
    action_line_tags = [] if candidate.action_line == "default" else [candidate.action_line]
    if candidate.action_line not in known_action_lines:
        warnings.append(f"Unknown action line tag: {candidate.action_line}.")
        action_line_tags = [candidate.action_line]
    payload = {
        "name": candidate.recommended_scope_name,
        "description": f"Promotion preview for branch candidate {candidate.candidate_id}",
        "position_family": candidate.position_family,
        "street": candidate.street,
        "config_id": config_id,
        "stack_bb": stack_bb,
        "pot_bb": 6.5,
        "board_textures": ["dry", "wet", "paired"],
        "hero_buckets": ["top_pair", "flush_draw", "air"],
        "runout_textures": ["blank", "overcard", "flush_completing"],
        "max_boards": 6,
        "max_runouts_per_board": 1,
        "hands_per_board": 3,
        "action_line_tags": action_line_tags,
        "range_profile_id": None,
    }
    if overrides is not None:
        override_values = _promotion_override_values(overrides)
        override_values.pop("config_id", None)
        override_values.pop("auto_run", None)
        override_values.pop("max_items", None)
        payload.update(override_values)
    try:
        return SpotPackGenerateRequest.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc


def _promotion_override_values(overrides: KnowledgeBaseBranchCandidatePromotionOverrides) -> Dict[str, object]:
    values: Dict[str, object] = {}
    preset_id = getattr(overrides, "preset_id", None)
    if preset_id:
        preset = PROMOTION_PRESETS.get(preset_id)
        if preset is None:
            raise HTTPException(status_code=422, detail=f"Unknown promotion preset: {preset_id}")
        values.update(dict(preset["overrides"]))
    explicit = overrides.model_dump(exclude_unset=True, exclude_none=True)
    explicit.pop("preset_id", None)
    values.update(explicit)
    return values


def _branch_candidate_draft_for_situation(situation: PokerSituation) -> KnowledgeBaseBranchCandidateDraft:
    shape = _branch_shape_for_situation(situation)
    readable_position = shape["position_family"].replace("_vs_", " vs ").replace("_", " ")
    readable_street = shape["street"].title()
    readable_stack = shape["stack_depth"]
    return KnowledgeBaseBranchCandidateDraft(
        position_family=shape["position_family"],
        street=shape["street"],
        stack_depth=shape["stack_depth"],
        action_line=shape["action_line"],
        recommended_scope_name=f"{readable_position} {readable_street} {readable_stack}",
    )


def _candidate_branches_for_situation(db: Session, situation: PokerSituation, exact_shape: bool) -> List[KnowledgeBaseBranchRead]:
    target = _branch_shape_for_situation(situation)
    candidates: list[KnowledgeBaseBranchRead] = []
    for branch in _list_kb_branches(db):
        if branch.position_family != target["position_family"] or branch.street != target["street"]:
            continue
        if exact_shape:
            if branch.stack_depth == target["stack_depth"] and branch.action_line == target["action_line"]:
                candidates.append(branch)
        elif branch.action_line == target["action_line"] or branch.stack_depth == target["stack_depth"]:
            candidates.append(branch)
    candidates.sort(key=lambda item: (0 if item.is_primary else 1, 0 if item.is_ready else 1, item.branch_key))
    return candidates[:5]


def _branch_shape_for_situation(situation: PokerSituation) -> Dict[str, str]:
    hero = next((player for player in situation.players if player.seat == situation.hero_seat), None)
    villain = next((player for player in situation.players if player.seat != situation.hero_seat and player.is_active), None)
    position_family = f"{hero.position}_vs_{villain.position}" if hero and villain else "unknown"
    return {
        "position_family": position_family,
        "street": situation.street.value,
        "stack_depth": _format_stack_depth(hero.stack if hero else None),
        "action_line": _action_line_for_situation(situation),
    }


def _action_line_for_situation(situation: PokerSituation) -> str:
    actions = [action for action in situation.action_history if action.street == situation.street]
    if not actions:
        return "default"
    if len(actions) == 1 and actions[0].action_type.value == "check":
        return "check_to_ip_single_raised_pot"
    if any(action.action_type.value == "bet" for action in actions):
        return "flop_cbet"
    return "_".join(action.action_type.value for action in actions)


def _branch_for_build(db: Session, build) -> Optional[KnowledgeBaseBranchRead]:
    if build.is_archived or not build.pack_id:
        return None
    summary = _build_kb_summary(db, build)
    readiness = _build_kb_readiness(db, build)
    if not (summary.build.is_primary or readiness.can_activate):
        return None
    config = get_solver_config_version(db, summary.build.config_id)
    usage_status = _kb_usage_status(summary, config, _ev_source_distribution_for_build(db, summary.build.pack_id, summary.build.config_id))
    params = json.loads(summary.pack.generation_params_json) if summary.pack and summary.pack.generation_params_json else {}
    position_family = str(params.get("position_family") or summary.pack.position_family if summary.pack else "unknown")
    street = str(params.get("street") or summary.pack.street if summary.pack else "unknown")
    stack_depth = _format_stack_depth(params.get("stack_bb"))
    action_line = _branch_action_line(db, summary.build.pack_id, params)
    range_profile = str(params.get("range_profile_id") or "") or None
    branch_key = ":".join([position_family, street, stack_depth, action_line])
    return KnowledgeBaseBranchRead(
        branch_key=branch_key,
        build_id=summary.build.build_id,
        usage_status="primary" if summary.build.is_primary else "active_branch",
        position_family=position_family,
        street=street,
        stack_depth=stack_depth,
        action_line=action_line,
        range_profile=range_profile,
        planned_count=readiness.planned_count,
        solved_count=readiness.solved_count,
        validated_count=readiness.validated_count,
        ev_backed_count=readiness.ev_backed_count,
        is_primary=bool(summary.build.is_primary),
        is_ready=readiness.can_activate,
        is_archived=bool(summary.build.is_archived),
    )


def _branch_answer_fields(branch: Optional[KnowledgeBaseBranchRead]) -> Dict[str, Optional[str]]:
    return {
        "branch_key": branch.branch_key if branch else None,
        "branch_build_id": branch.build_id if branch else None,
        "branch_usage_status": branch.usage_status if branch else None,
    }


def _real_answer_library_message(branch: Optional[KnowledgeBaseBranchRead]) -> str:
    if branch is None:
        return "Готовое решение найдено в библиотеке."
    if branch.is_primary:
        return f"Готовое решение найдено в primary branch: {branch.branch_key}."
    return f"Готовое решение найдено в active branch: {branch.branch_key}."


def _format_stack_depth(value: object) -> str:
    try:
        return f"{float(value):g}bb"
    except (TypeError, ValueError):
        return "unknown_stack"


def _branch_action_line(db: Session, pack_id: str, params: Dict[str, object]) -> str:
    items = list_spot_pack_items(db, pack_id)
    if items:
        tags = json.loads(items[0].tags_json)
        action_tags = [tag for tag in tags.get("action_line", []) if tag not in {"flop", "turn", "river"}]
        if action_tags:
            return "_".join(action_tags)
    template = params.get("action_line_template_id")
    return str(template or "default")


def _build_kb_primary_audit(db: Session, record_event: bool = False) -> KnowledgeBasePrimaryAuditResponse:
    inventory = _build_kb_inventory(db)
    checks: list[KnowledgeBaseAuditCheck] = []
    samples: list[KnowledgeBaseRealAnswerSample] = []
    compare = None
    primary_rows = [build for build in list_knowledge_base_builds(db) if build.is_primary]
    _add_audit_check(checks, "primary_exists", "ok" if len(primary_rows) == 1 else "broken", f"Primary count: {len(primary_rows)}.")
    if len(primary_rows) != 1:
        audit = _finish_primary_audit(inventory.primary_build_id, inventory.previous_primary_build_ids, checks, None, samples)
        if record_event:
            _record_primary_audit_event(db, audit)
        return audit
    primary = primary_rows[0]
    primary_summary = _build_kb_summary(db, primary)
    readiness = _build_kb_readiness(db, primary)
    _add_audit_check(checks, "primary_not_archived", "ok" if not primary.is_archived else "broken", f"Primary archived: {bool(primary.is_archived)}.")
    _add_audit_check(checks, "primary_ready", "ok" if readiness.can_activate else "broken", readiness.message)
    _add_audit_check(checks, "no_failed_items", "ok" if readiness.failed_count == 0 else "broken", f"Failed items: {readiness.failed_count}.")
    _add_audit_check(checks, "no_quality_warnings", "ok" if readiness.warning_count == 0 else "warning", f"Quality warnings: {readiness.warning_count}.")
    _add_audit_check(checks, "all_ev_backed", "ok" if readiness.ev_backed_count == readiness.planned_count else "broken", f"EV-backed: {readiness.ev_backed_count}/{readiness.planned_count}.")
    if inventory.previous_primary_build_ids:
        previous = get_knowledge_base_build(db, inventory.previous_primary_build_ids[0])
        if previous is not None:
            compare = _compare_kb_builds(db, primary, previous)
            _add_audit_check(checks, "previous_primary_available", "ok" if not previous.is_archived else "warning", f"Previous primary: {previous.build_id}.")
            _add_audit_check(checks, "primary_coverage_compare", "ok" if compare.recommendation in {"primary_superset", "primary_equivalent"} else "broken", f"Compare recommendation: {compare.recommendation}.")
            samples.extend(_sample_real_answers_for_build(db, previous, 3))
    samples.extend(_sample_real_answers_for_build(db, primary, 3, exclude_spot_ids={item.spot_id for item in list_spot_pack_items(db, previous.pack_id)} if inventory.previous_primary_build_ids and (previous := get_knowledge_base_build(db, inventory.previous_primary_build_ids[0])) and previous.pack_id else set()))
    for sample in samples:
        ok = sample.status == "ready" and sample.source == "library" and sample.solver_kind == "texas_solver" and sample.quality_status == "validated" and sample.ev_source == "texas_solver_action_evs" and sample.has_recommendation
        _add_audit_check(checks, f"real_answer_sample_{sample.spot_id[:24]}", "ok" if ok else "broken", f"{sample.status}/{sample.source}/{sample.quality_status}/{sample.ev_source}.")
    audit = _finish_primary_audit(primary_summary.build.build_id, inventory.previous_primary_build_ids, checks, compare, samples)
    if record_event:
        _record_primary_audit_event(db, audit)
    return audit


def _build_kb_coverage_gaps(db: Session) -> KnowledgeBaseCoverageGapsResponse:
    audit = _build_kb_primary_audit(db, record_event=False)
    gate_status = _gate_status_from_audit(audit)
    primary = get_knowledge_base_build(db, audit.primary_build_id) if audit.primary_build_id else None
    covered_scope_ids = sorted(
        {
            build.scope_id
            for build in list_knowledge_base_builds(db)
            if not build.is_archived and (build.is_primary or _build_kb_readiness(db, build).can_activate)
        }
    )
    all_scope_ids = [scope.scope_id for scope in list_kb_scopes()]
    missing_scope_ids = [scope_id for scope_id in all_scope_ids if scope_id not in covered_scope_ids]
    board_distribution: dict[str, int] = {}
    hero_distribution: dict[str, int] = {}
    action_line_distribution: dict[str, int] = {}
    range_profile_distribution: dict[str, int] = {}
    street_distribution: dict[str, int] = {}
    stack_distribution: dict[str, int] = {}
    position_distribution: dict[str, int] = {}
    warnings: list[str] = []
    if primary and primary.pack_id:
        for item in list_spot_pack_items(db, primary.pack_id):
            tags = json.loads(item.tags_json)
            _count_many(board_distribution, tags.get("board", []))
            _count_many(hero_distribution, tags.get("hero", []))
            _count_many(action_line_distribution, tags.get("action_line", []))
            if tags.get("range_profile"):
                _count_many(range_profile_distribution, [tags["range_profile"]])
            if tags.get("street"):
                _count_many(street_distribution, [tags["street"]])
            spot = get_spot_definition(db, item.spot_id)
            if spot:
                situation = PokerSituation.model_validate(json.loads(spot.situation_json))
                _count_many(stack_distribution, [f"{situation.players[situation.hero_seat].stack:g}bb"])
                hero_player = next((player for player in situation.players if player.seat == situation.hero_seat), None)
                villain_player = next((player for player in situation.players if player.seat != situation.hero_seat), None)
                if hero_player and villain_player:
                    _count_many(position_distribution, [f"{hero_player.position}_vs_{villain_player.position}"])
    else:
        warnings.append("No primary build is available for coverage gap calculation.")
    if gate_status == "blocked":
        warnings.append("Expansion gate is blocked until primary audit is fixed or rolled back.")
    return KnowledgeBaseCoverageGapsResponse(
        primary_build_id=audit.primary_build_id,
        audit_status=audit.status,
        gate_status=gate_status,
        covered_scope_ids=covered_scope_ids,
        missing_scope_ids=missing_scope_ids,
        board_texture_coverage=board_distribution,
        hero_bucket_coverage=hero_distribution,
        action_line_coverage=action_line_distribution,
        range_profile_coverage=range_profile_distribution,
        street_coverage=street_distribution,
        stack_depth_coverage=stack_distribution,
        position_family_coverage=position_distribution,
        warnings=warnings,
    )


def _build_kb_next_expansions(db: Session, config_id: Optional[str] = None) -> KnowledgeBaseNextExpansionsResponse:
    audit = _build_kb_primary_audit(db, record_event=False)
    gate_status = _gate_status_from_audit(audit)
    if gate_status == "blocked":
        return KnowledgeBaseNextExpansionsResponse(
            primary_build_id=audit.primary_build_id,
            audit_status=audit.status,
            gate_status=gate_status,
            reason=audit.recommendation,
            config_id=config_id,
            recommendations=[],
        )
    target_config_id = config_id or _default_kb_expansion_config_id(db, audit.primary_build_id)
    if target_config_id is None:
        return KnowledgeBaseNextExpansionsResponse(
            primary_build_id=audit.primary_build_id,
            audit_status=audit.status,
            gate_status=gate_status,
            reason="No solver config is available for expansion planning.",
            config_id=None,
            recommendations=[],
        )
    covered_scope_ids = {
        build.scope_id
        for build in list_knowledge_base_builds(db)
        if not build.is_archived and (build.is_primary or _build_kb_readiness(db, build).can_activate)
    }
    recommendations: list[KnowledgeBaseNextExpansionRecommendation] = []
    for scope in list_kb_scopes():
        if scope.scope_id in covered_scope_ids and "expansion" not in scope.scope_id:
            continue
        recommendation = _estimate_next_expansion_scope(db, scope, target_config_id)
        if recommendation.estimated_new_spots == 0 and recommendation.estimated_solved_spots >= recommendation.estimated_spots:
            continue
        recommendations.append(recommendation)
    recommendations.sort(key=lambda item: (item.priority, item.estimated_new_spots), reverse=True)
    return KnowledgeBaseNextExpansionsResponse(
        primary_build_id=audit.primary_build_id,
        audit_status=audit.status,
        gate_status=gate_status,
        reason="Primary is healthy; future expansion can proceed." if gate_status == "allowed" else audit.recommendation,
        config_id=target_config_id,
        recommendations=recommendations[:8],
    )


def _estimate_next_expansion_scope(db: Session, scope, config_id: str) -> KnowledgeBaseNextExpansionRecommendation:
    params = build_scope_spot_pack_request(scope, config_id, scope.name)
    params = _apply_range_profile_config(params, db)
    generated = generate_spot_pack(params)
    preview = _build_kb_expansion_preview(db, scope.scope_id, params.config_id, generated)
    risk = scope.roadmap_risk if scope.roadmap_risk in {"low", "medium", "high"} else "medium"
    risk_penalty = {"low": 0, "medium": 8, "high": 18}[risk]
    coverage_bonus = min(preview.new_spot_count, 80) // 4
    priority = max(1, min(100, int(scope.roadmap_priority + coverage_bonus - risk_penalty)))
    estimated_seconds = float(preview.total_spots * {"low": 20, "medium": 35, "high": 60}[risk])
    warnings = list(preview.warnings)
    if preview.new_spot_count == 0:
        warnings.append("No new spots estimated for this scope.")
    if preview.total_spots >= 60:
        warnings.append("Large scope; solve in small chunks first.")
    return KnowledgeBaseNextExpansionRecommendation(
        scope_id=scope.scope_id,
        name=scope.name,
        priority=priority,
        reason=scope.roadmap_reason,
        risk=risk,
        estimated_spots=preview.total_spots,
        estimated_new_spots=preview.new_spot_count,
        estimated_existing_spots=preview.existing_spot_count,
        estimated_solved_spots=preview.solved_count,
        estimated_seconds=estimated_seconds,
        recommendation=preview.recommendation,
        warnings=warnings,
    )


def _gate_status_from_audit(audit: KnowledgeBasePrimaryAuditResponse) -> str:
    if audit.status == "broken":
        return "blocked"
    if audit.status == "warning":
        return "warning"
    return "allowed"


def _default_kb_expansion_config_id(db: Session, primary_build_id: Optional[str]) -> Optional[str]:
    if primary_build_id:
        primary = get_knowledge_base_build(db, primary_build_id)
        if primary:
            return primary.config_id
    config = next((item for item in list_solver_config_versions(db) if is_real_solver_kind(item.solver_kind)), None)
    return config.config_id if config else None


def _ev_source_distribution_for_build(db: Session, pack_id: Optional[str], config_id: str) -> Dict[str, int]:
    distribution: dict[str, int] = {}
    if not pack_id:
        return distribution
    for item in list_spot_pack_items(db, pack_id):
        solution = get_solution_record(db, build_solution_id(item.spot_id, config_id))
        value = solution.ev_source if solution and solution.ev_source else "unknown"
        distribution[value] = distribution.get(value, 0) + 1
    return distribution


def _duplicate_spot_count(db: Session, pack_id: Optional[str]) -> int:
    if not pack_id:
        return 0
    counts: dict[str, int] = {}
    for item in list_spot_pack_items(db, pack_id):
        counts[item.spot_id] = counts.get(item.spot_id, 0) + 1
    return len([spot_id for spot_id, count in counts.items() if count > 1])


def _kb_usage_status(summary: KnowledgeBaseBuildSummary, config, ev_distribution: Dict[str, int]) -> str:
    if summary.build.is_primary:
        return "primary"
    if summary.build.is_archived:
        return "archived"
    coverage = summary.coverage
    quality = coverage.get("quality_status_distribution", {})
    source = coverage.get("solver_source_distribution", {})
    if source.get("demo", 0) > 0 or (config and is_demo_solver_kind(config.solver_kind)):
        return "demo"
    if summary.build.failed_count > 0:
        return "diagnostic"
    if quality.get("warning", 0) > 0 or ev_distribution.get("not_available", 0) > 0:
        return "diagnostic"
    if (
        summary.build.status == "completed"
        and summary.build.planned_count > 0
        and summary.build.solved_count == summary.build.planned_count
        and quality.get("validated", 0) == summary.build.planned_count
        and ev_distribution.get("texas_solver_action_evs", 0) == summary.build.planned_count
    ):
        return "active"
    return "candidate"


def _kb_usage_recommendation(usage_status: str) -> str:
    return {
        "active": "Primary real EV-backed source.",
        "primary": "Explicit primary real EV-backed source.",
        "candidate": "Real candidate; finish solving and verify quality before using as primary.",
        "diagnostic": "Diagnostic source; keep for debugging, not primary recommendations.",
        "demo": "Demo source; useful for UI/pipeline testing only.",
        "archived": "Archived source; kept for history and excluded from default recommendations.",
    }.get(usage_status, "Review manually.")


def _archived_only_solution_ids(db: Session) -> set[str]:
    archived_ids: set[str] = set()
    open_ids: set[str] = set()
    for build in list_knowledge_base_builds(db):
        if not build.pack_id:
            continue
        target = archived_ids if build.is_archived else open_ids
        for item in list_spot_pack_items(db, build.pack_id):
            target.add(build_solution_id(item.spot_id, build.config_id))
    return archived_ids - open_ids


def _primary_solution_ids(db: Session) -> set[str]:
    solution_ids: set[str] = set()
    for build in list_knowledge_base_builds(db):
        if not build.is_primary or build.is_archived or not build.pack_id:
            continue
        for item in list_spot_pack_items(db, build.pack_id):
            solution_ids.add(build_solution_id(item.spot_id, build.config_id))
    return solution_ids


def _open_batch_status_by_solution(db: Session) -> Dict[str, str]:
    statuses: dict[str, str] = {}
    priority = {"running": 0, "queued": 1, "failed": 2, "skipped": 3, "cancelled": 4}
    for batch in list_batch_solve_jobs(db):
        for item in list_batch_solve_items(db, batch.id):
            if item.status not in priority:
                continue
            current = statuses.get(item.solution_id)
            if current is None or priority[item.status] < priority.get(current, 99):
                statuses[item.solution_id] = item.status
    return statuses


def _requeue_archived_only_batch_items(db: Session, batch_id: int) -> None:
    archived_only = _archived_only_solution_ids(db)
    if not archived_only:
        return
    changed = False
    for item in list_batch_solve_items(db, batch_id):
        if item.status == "skipped" and item.solution_id in archived_only:
            item.status = "queued"
            item.finished_at = None
            db.add(item)
            changed = True
    if changed:
        db.commit()
        refresh_batch_counts(db, batch_id)


def _distribution_delta(left: Dict[str, int], right: Dict[str, int]) -> Dict[str, int]:
    keys = set(left) | set(right)
    return {key: int(left.get(key, 0)) - int(right.get(key, 0)) for key in sorted(keys)}


def _scope_requires_healthy_primary(scope_id: str) -> bool:
    return "expansion" in scope_id


def _record_kb_event(
    db: Session,
    event_type: str,
    build_id: Optional[str] = None,
    related_build_id: Optional[str] = None,
    status: str = "info",
    message: str = "",
    metadata: Optional[Dict[str, object]] = None,
) -> object:
    return create_knowledge_base_event(
        db,
        event_type=event_type,
        build_id=build_id,
        related_build_id=related_build_id,
        status=status,
        message=message,
        metadata_json=json.dumps(metadata or {}, sort_keys=True, separators=(",", ":")),
    )


def _build_decision_advisor_response(
    payload: DecisionAdvisorRequest,
    answer: RealAnswerResponse,
    normalized_spot: Dict[str, object],
) -> DecisionAdvisorResponse:
    recommendation = answer.recommendation
    confidence = recommendation.confidence if recommendation is not None else 0.0
    warnings = list(answer.match_warnings)
    if recommendation and recommendation.warning:
        warnings.append(recommendation.warning)
    if answer.is_demo_solver:
        warnings.append("Ответ основан на demo/fake solver или fallback и не должен считаться настоящим GTO.")
    if answer.status in {"queued", "no_solution"}:
        warnings.append("Готового решения пока нет: нужно досчитать этот exact spot или расширить базу.")
    if answer.status == "unsupported":
        warnings.append("Текущая ситуация вне поддерживаемого solver scope.")

    actions = recommendation.actions if recommendation is not None else []
    best_action = recommendation.recommended_action if recommendation is not None else None
    return DecisionAdvisorResponse(
        status=answer.status,
        source=answer.source,
        confidence=confidence,
        confidence_level=_decision_confidence_level(confidence, answer),
        best_action=best_action,
        actions=actions,
        spot_id=answer.spot_id,
        config_id=answer.config_id,
        solution_id=answer.solution_id,
        job_id=answer.job_id,
        matched_spot_id=answer.matched_spot_id,
        matched_solution_id=answer.matched_solution_id,
        similarity_score=answer.similarity_score,
        normalized_spot=normalized_spot,
        warnings=list(dict.fromkeys(warnings)),
        explanation=_decision_explanation(answer, best_action is not None),
        answer=answer,
    )


def _build_decision_response(advisor: DecisionAdvisorResponse) -> DecisionResponse:
    actions = [_decision_action_option(action) for action in advisor.actions]
    best_action = _decision_action_option(advisor.best_action) if advisor.best_action else None
    legal_actions = []
    if advisor.answer.analysis is not None:
        legal_actions = [action.label for action in advisor.answer.analysis.legal_actions]
    return DecisionResponse(
        status=advisor.status,
        source=advisor.source,
        source_label_ru=_decision_source_label(advisor.source),
        confidence=advisor.confidence,
        confidence_level=advisor.confidence_level,
        best_action=best_action,
        actions=actions,
        legal_actions=legal_actions,
        spot_id=advisor.spot_id,
        config_id=advisor.config_id,
        solution_id=advisor.solution_id,
        job_id=advisor.job_id,
        matched_spot_id=advisor.matched_spot_id,
        matched_solution_id=advisor.matched_solution_id,
        similarity_score=advisor.similarity_score,
        normalized_spot=advisor.normalized_spot,
        summary_ru=_decision_summary_ru(advisor, best_action),
        explanation_ru=_decision_explanation_ru(advisor, best_action, actions),
        warnings=advisor.warnings,
        next_steps=_decision_next_steps(advisor),
        advisor_response=advisor,
    )


def _build_decision_json_response(decision: DecisionResponse, parsed) -> DecisionJsonResponse:
    plus_ev = [action for action in decision.actions if action.category == "plus_ev"]
    mixed = [action for action in decision.actions if action.category == "mixed"]
    minus_ev = [action for action in decision.actions if action.category == "minus_ev"]
    bad = [
        action
        for action in decision.actions
        if action.verdict == "bad" or action.category == "minus_ev" or action.ev_delta_from_best <= -1.0
    ]
    warnings = list(decision.warnings)
    warnings.extend(parsed.warnings)
    if parsed.derived.get("stack_pressure"):
        pressure = parsed.derived["stack_pressure"]
        if pressure.get("hero_covers_seats"):
            warnings.append("Hero covers at least one active opponent; stack pressure is included in normalized context.")
        if pressure.get("seats_covering_hero"):
            warnings.append("At least one active opponent covers hero; bust-out/ICM pressure may matter in tournaments.")
    return DecisionJsonResponse(
        status=decision.status,
        source=decision.source,
        confidence=decision.confidence,
        confidence_level=decision.confidence_level,
        best_action=decision.best_action,
        plus_ev_actions=plus_ev,
        mixed_actions=mixed,
        minus_ev_actions=minus_ev,
        bad_actions=bad,
        actions=decision.actions,
        legal_actions=decision.legal_actions,
        warnings=list(dict.fromkeys(warnings)),
        summary_ru=decision.summary_ru,
        explanation_ru=decision.explanation_ru,
        normalized_spot=decision.normalized_spot,
        derived_input=parsed.derived,
        situation=parsed.situation,
        spot_id=decision.spot_id,
        config_id=decision.config_id,
        solution_id=decision.solution_id,
        job_id=decision.job_id,
        matched_spot_id=decision.matched_spot_id,
        matched_solution_id=decision.matched_solution_id,
        similarity_score=decision.similarity_score,
        advisor_response=decision.advisor_response,
    )


def _analysis_with_seed_metadata(
    analysis: DecisionAnalysis,
    case_id: str,
    seed_run_id: Optional[str],
    cleanup_tag: str,
) -> DecisionAnalysis:
    metadata = dict(analysis.metadata or {})
    metadata.update(
        {
            "case_id": case_id,
            "seed_run_id": seed_run_id,
            "cleanup_tag": cleanup_tag,
            "created_by": "advice_quality_gate",
            "seeded_at": datetime.utcnow().isoformat(),
        }
    )
    return analysis.model_copy(update={"metadata": metadata})


def _require_debug_advice_fixture_access(request: Request, action: str) -> None:
    if os.getenv("ENABLE_DEBUG_ADVICE_SEED", "").lower() not in {"1", "true", "yes", "on"}:
        raise HTTPException(status_code=404, detail=f"Debug advice fixture {action} endpoint is disabled.")
    expected_token = os.getenv("DEBUG_ADVICE_FIXTURE_TOKEN")
    if not expected_token:
        return
    provided_token = request.headers.get("x-debug-token")
    if provided_token != expected_token:
        raise HTTPException(status_code=403, detail="Invalid or missing debug fixture token.")


def _record_advice_fixture_audit_event(
    db: Session,
    *,
    request: Request,
    action: str,
    payload: Any,
    result_status: str,
    success: bool,
    spot_id: Optional[str] = None,
    config_id: Optional[str] = None,
    solution_id: Optional[str] = None,
    reason: Optional[str] = None,
) -> None:
    create_advice_fixture_audit_event(
        db,
        event_id=f"advice_fixture_audit_{uuid.uuid4().hex[:16]}",
        action=action,
        case_id=payload.case_id,
        seed_run_id=payload.seed_run_id,
        cleanup_tag=payload.cleanup_tag,
        spot_id=spot_id or getattr(payload, "spot_id", None),
        config_id=config_id or getattr(payload, "config_id", None),
        solution_id=solution_id or getattr(payload, "solution_id", None),
        result_status=result_status,
        success=success,
        reason=reason,
        cleanup_mode=getattr(payload, "cleanup_mode", None),
        overwrite_existing=bool(getattr(payload, "overwrite_existing", False)),
        debug_token_configured=bool(os.getenv("DEBUG_ADVICE_FIXTURE_TOKEN")),
        request_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )


def _solution_seed_metadata(solution) -> Dict[str, object]:
    try:
        analysis = DecisionAnalysis.model_validate_json(solution.analysis_json)
    except Exception:
        return {}
    return dict(analysis.metadata or {})


def _solution_has_cleanup_tag(solution, cleanup_tag: str) -> bool:
    return _solution_seed_metadata(solution).get("cleanup_tag") == cleanup_tag


def _cleanup_safety_warnings(solution, payload: AdviceFixtureCleanupRequest) -> List[str]:
    warnings: List[str] = []
    metadata = _solution_seed_metadata(solution)
    if metadata.get("cleanup_tag") != payload.cleanup_tag:
        warnings.append("Cleanup tag does not match; refusing to touch non-seeded solution.")
    if payload.seed_run_id and metadata.get("seed_run_id") != payload.seed_run_id:
        warnings.append("Seed run id does not match; refusing cleanup.")
    if payload.spot_id and solution.spot_id != payload.spot_id:
        warnings.append("Spot id does not match solution record.")
    if payload.config_id and solution.config_id != payload.config_id:
        warnings.append("Config id does not match solution record.")
    return warnings


def _decision_action_option(action) -> DecisionActionOption:
    category = _decision_action_category(action)
    return DecisionActionOption(
        action_type=action.action_type,
        label=action.label,
        amount=action.amount,
        ev_bb=action.ev_bb,
        ev_delta_from_best=action.ev_delta_from_best,
        frequency_percent=action.frequency_percent,
        profitability_percent=action.profitability_percent,
        verdict=action.verdict,
        category=category,
        summary_ru=_decision_action_summary_ru(action, category),
        is_best=action.is_best,
        is_plus_ev=action.is_plus_ev,
        is_minus_ev=action.is_minus_ev,
    )


def _decision_action_category(action) -> str:
    if action.is_best:
        return "best"
    if action.is_minus_ev:
        return "minus_ev"
    if action.verdict == "mixed":
        return "mixed"
    if action.is_plus_ev:
        return "plus_ev"
    return "unavailable"


def _decision_action_summary_ru(action, category: str) -> str:
    ev = f"{action.ev_bb:+.2f} bb"
    freq = f"{action.frequency_percent:.1f}%"
    profit = f"{action.profitability_percent:.1f}%"
    if category == "best":
        if action.ev_bb < 0:
            return f"Лучшее из доступных действий, но EV отрицательный: {ev}. Это наименее минусовый вариант; частота {freq}, плюсовость {profit}."
        return f"Лучшее действие: EV {ev}, частота {freq}, плюсовость {profit}."
    if category == "plus_ev":
        return f"Плюсовая альтернатива: EV {ev}, частота {freq}, плюсовость {profit}."
    if category == "mixed":
        return f"Смешанное действие: EV {ev}, частота {freq}, плюсовость {profit}, но EV заметно ниже лучшего."
    if category == "minus_ev":
        return f"Минусовое действие: EV {ev}, отставание от лучшего {action.ev_delta_from_best:+.2f} bb."
    return f"Действие без надежной оценки: EV {ev}, частота {freq}."
    if category == "best":
        return f"Лучшее действие: EV {ev}, частота {freq}, плюсовость {profit}."
    if category == "plus_ev":
        return f"Плюсовая альтернатива: EV {ev}, частота {freq}, плюсовость {profit}."
    if category == "mixed":
        return f"Смешанное действие: EV {ev}, частота {freq}, плюсовость {profit}."
    if category == "minus_ev":
        return f"Минусовое действие: EV {ev}, отставание от лучшего {action.ev_delta_from_best:+.2f} bb."
    return f"Действие без надежной оценки: EV {ev}, частота {freq}."


def _decision_source_label(source: str) -> str:
    labels = {
        "library": "Точное решение из базы",
        "similar_library": "Похожий solved spot",
        "cache": "Кэш анализа",
        "queued": "Поставлено в очередь solver",
        "mock_fallback": "Предварительный fallback",
        "unsupported": "Не поддерживается текущим solver scope",
        "none": "Нет готового решения",
        "error": "Ошибка",
    }
    return labels.get(source, source)


def _decision_summary_ru(advisor: DecisionAdvisorResponse, best_action: Optional[DecisionActionOption]) -> str:
    if best_action:
        if best_action.ev_bb < 0:
            return f"Лучший доступный вариант: {best_action.label}, но EV отрицательный ({best_action.ev_bb:+.2f} bb). Источник: {_decision_source_label(advisor.source)}. Уверенность: {advisor.confidence_level}."
        return f"Лучшее действие: {best_action.label}. Источник: {_decision_source_label(advisor.source)}. Уверенность: {advisor.confidence_level}."
    if advisor.status == "queued":
        return "Готового решения пока нет: exact spot поставлен в очередь solver."
    if advisor.status == "unsupported":
        return "Ситуация пока вне поддерживаемого solver scope."
    return "Готового действия нет: нужно пополнить базу решений или включить fallback для предварительной оценки."


def _decision_explanation_ru(
    advisor: DecisionAdvisorResponse,
    best_action: Optional[DecisionActionOption],
    actions: List[DecisionActionOption],
) -> str:
    if best_action:
        plus_clean = [action.label for action in actions if action.category == "plus_ev"]
        mixed_clean = [action.label for action in actions if action.category == "mixed"]
        minus_clean = [action.label for action in actions if action.category == "minus_ev"]
        bad_clean = [action.label for action in actions if action.category == "minus_ev" or action.ev_delta_from_best <= -1.0]
        clean_parts = [advisor.explanation, best_action.summary_ru]
        if best_action.ev_bb < 0:
            clean_parts.append("В этом споте лучший вариант все равно имеет отрицательный EV, поэтому цель - минимизировать потери.")
        if plus_clean:
            clean_parts.append(f"Плюсовые альтернативы: {', '.join(plus_clean)}.")
        if mixed_clean:
            clean_parts.append(f"Смешанные варианты заметно уступают лучшему EV или требуют осторожности: {', '.join(mixed_clean)}.")
        if minus_clean:
            clean_parts.append(f"Минусовые действия: {', '.join(minus_clean)}.")
        if bad_clean:
            clean_parts.append(f"Лучше избегать: {', '.join(dict.fromkeys(bad_clean))}.")
        if advisor.source in {"mock_fallback", "similar_library"}:
            clean_parts.append("Используй это как подсказку для обучения, а не как точный GTO ответ.")
        return " ".join(clean_parts)
    if not best_action:
        return advisor.explanation
    plus = [action.label for action in actions if action.category == "plus_ev"]
    minus = [action.label for action in actions if action.category == "minus_ev"]
    parts = [advisor.explanation, best_action.summary_ru]
    if plus:
        parts.append(f"Допустимые альтернативы: {', '.join(plus)}.")
    if minus:
        parts.append(f"Минусовые действия: {', '.join(minus)}.")
    if advisor.source in {"mock_fallback", "similar_library"}:
        parts.append("Используй это как подсказку для обучения, а не как точный GTO ответ.")
    return " ".join(parts)


def _decision_next_steps(advisor: DecisionAdvisorResponse) -> List[str]:
    if advisor.source == "library":
        return ["Можно использовать ответ как основной ориентир для этого exact spot."]
    if advisor.source == "similar_library":
        return ["Проверь similarity и match warnings.", "Поставь exact spot в очередь, чтобы заменить похожий ответ точным."]
    if advisor.status == "queued":
        return ["Дождись завершения solver job.", "После расчета сохрани результат в базу решений."]
    if advisor.source == "mock_fallback":
        return ["Пополнить базу solved spots для этого типа ситуации.", "Не считать fallback полноценным GTO решением."]
    if advisor.status == "unsupported":
        return ["Расширить solver scope или создать отдельную ветку знаний для такого спота."]
    return ["Создать или импортировать solved spot для этой ситуации."]


def _decision_confidence_level(confidence: float, answer: RealAnswerResponse) -> str:
    if answer.source == "library" and confidence >= 0.75 and answer.is_real_solver:
        return "high"
    if answer.source in {"library", "cache", "similar_library"} and confidence >= 0.5:
        return "medium"
    if answer.source == "mock_fallback" or confidence > 0:
        return "low"
    return "unavailable"


def _decision_explanation(answer: RealAnswerResponse, has_recommendation: bool) -> str:
    if answer.source == "library" and has_recommendation:
        return "Найдено exact решение в базе. Используй лучший EV и частоты как основную подсказку."
    if answer.source == "similar_library" and has_recommendation:
        return "Точного решения нет, показан ближайший похожий solved spot. Это подсказка, а не exact GTO."
    if answer.source == "cache" and has_recommendation:
        return "Ответ взят из decision cache для нормализованной ситуации."
    if answer.source == "mock_fallback" and has_recommendation:
        return "Показан fallback-анализ. Он полезен для интерфейса и smoke flow, но не является GTO."
    if answer.status == "queued":
        return "Готового решения нет. Exact spot поставлен в очередь solver-а."
    if answer.status == "unsupported":
        return "Эта ситуация пока не поддерживается текущим solver scope."
    return "Готового надежного решения нет. Нужно пополнить базу или включить fallback только для диагностики."


def _record_decision_advisor_event(
    db: Session,
    payload: DecisionAdvisorRequest,
    response: DecisionAdvisorResponse,
) -> object:
    actor = _normalize_manual_action_actor(payload.actor)
    metadata = {
        "actor": actor,
        "request_label": payload.request_label,
        "status": response.status,
        "source": response.source,
        "confidence": response.confidence,
        "confidence_level": response.confidence_level,
        "spot_id": response.spot_id,
        "config_id": response.config_id,
        "solution_id": response.solution_id,
        "job_id": response.job_id,
        "matched_spot_id": response.matched_spot_id,
        "matched_solution_id": response.matched_solution_id,
        "similarity_score": response.similarity_score,
        "best_action": response.best_action.label if response.best_action else None,
        "best_ev_bb": response.best_action.ev_bb if response.best_action else None,
        "normalized_spot": response.normalized_spot,
        "warnings": response.warnings,
    }
    return _record_kb_event(
        db,
        event_type="decision_advisor_requested",
        status=response.status,
        message=f"Decision Advisor request by {actor}: {response.status}/{response.source}.",
        metadata=metadata,
    )


def _record_situation_parse_event(
    db: Session,
    payload: SituationParseRequest,
    response: SituationParseResponse,
) -> object:
    actor = _normalize_manual_action_actor(payload.actor)
    metadata = {
        "actor": actor,
        "valid": response.valid,
        "confidence": response.confidence,
        "confidence_level": response.confidence_level,
        "missing_fields": response.missing_fields,
        "warnings": response.warnings,
        "errors": response.errors,
        "parsed_fields": response.parsed_fields,
        "situation": response.situation.model_dump(mode="json") if response.situation else None,
        "raw_text": payload.text,
    }
    status = "ok" if response.valid else "warning"
    return _record_kb_event(
        db,
        event_type="decision_situation_draft_created",
        status=status,
        message=f"Situation draft parsed by {actor}: {response.confidence_level}.",
        metadata=metadata,
    )


def _capture_session_inbox_sender(
    text: str,
    source_ref: str,
    artifacts: List[Dict[str, Any]],
    config: Dict[str, Any],
    source: str,
) -> int:
    allowed_default_keys = {
        "hero_position",
        "villain_position",
        "hero_stack",
        "villain_stack",
        "pot_size",
        "to_call",
        "street",
        "small_blind",
        "big_blind",
        "ante",
        "tournament_stage",
    }
    defaults = {
        key: value
        for key, value in dict(config.get("defaults") or {}).items()
        if key in allowed_default_keys and value is not None
    }
    payload = SituationInboxRequest(
        source=source,
        source_ref=source_ref,
        mode="text",
        text=text or "Empty capture tick.",
        actor=str(config.get("actor") or "capture_session"),
        auto_parse=True,
        defaults=defaults,
        external_artifacts=artifacts,
    )
    db = SessionLocal()
    try:
        duplicate = _find_duplicate_inbox_event(db, payload)
        if duplicate is not None:
            return int(duplicate.id)
        response = _build_inbox_response(payload)
        event = _record_decision_inbox_event(db, payload, response)
        return int(event.id)
    finally:
        db.close()


def _record_capture_tick_event(tick: Dict[str, Any], config: Dict[str, Any]) -> None:
    metadata = _capture_tick_metadata(tick, config)
    db = SessionLocal()
    try:
        _record_kb_event(
            db,
            event_type="capture_session_tick",
            status=str(tick.get("decision_status") or "captured"),
            message=f"Capture tick {tick.get('source_ref')}: {tick.get('decision_status')}.",
            metadata=metadata,
        )
    finally:
        db.close()


def _capture_tick_metadata(tick: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    return jsonable_encoder(
        {
            "session_id": tick.get("session_id"),
            "source_ref": tick.get("source_ref"),
            "source": config.get("source") or "screen_capture_local",
            "screenshot": tick.get("screenshot"),
            "captured_at": tick.get("captured_at"),
            "decision_status": tick.get("decision_status"),
            "text": tick.get("text"),
            "ocr_regions": tick.get("ocr_regions") or [],
            "card_regions": tick.get("card_regions") or [],
            "parse_result": tick.get("parse_result"),
            "situation": tick.get("situation"),
            "advisor_response": tick.get("advisor_response"),
            "missing_fields": tick.get("missing_fields") or [],
            "warnings": tick.get("warnings") or [],
            "artifacts": tick.get("artifacts") or [],
            "inbox_id": tick.get("inbox_id"),
        }
    )


def _build_capture_tick_history_response(
    db: Session,
    *,
    limit: int = 50,
    session_id: Optional[str] = None,
    source: Optional[str] = None,
    decision_status: Optional[str] = None,
    has_warnings: Optional[bool] = None,
    needs_review: Optional[bool] = None,
) -> CaptureTickHistoryResponse:
    reviews = _capture_tick_reviews_by_source_ref(db)
    summaries: List[CaptureTickSummary] = []
    status_counts: Dict[str, int] = {}
    warning_count = 0
    review_count = 0
    for event in list_knowledge_base_events(db, 1000):
        if event.event_type != "capture_session_tick":
            continue
        metadata = _event_metadata(event)
        if session_id and metadata.get("session_id") != session_id:
            continue
        if source and metadata.get("source") != source:
            continue
        if decision_status and metadata.get("decision_status") != decision_status:
            continue
        warnings = list(metadata.get("warnings") or [])
        if has_warnings is not None and bool(warnings) != has_warnings:
            continue
        source_ref = str(metadata.get("source_ref") or "")
        review = reviews.get(source_ref, {})
        review_status = str(review.get("review_status") or "new")
        review_reason = review_status if review_status != "new" else _automatic_capture_review_reason(metadata)
        is_review_item = review_status not in {"accepted", "ignored"} and (review_reason != "accepted_candidate" or bool(warnings))
        if needs_review is not None and is_review_item != needs_review:
            continue
        status = str(metadata.get("decision_status") or "captured")
        status_counts[status] = status_counts.get(status, 0) + 1
        warning_count += 1 if warnings else 0
        review_count += 1 if is_review_item else 0
        summaries.append(_capture_tick_summary(metadata, review_status, review_reason))
        if len(summaries) >= max(1, min(limit, 200)):
            break
    return CaptureTickHistoryResponse(
        items=summaries,
        total_count=len(summaries),
        status_counts=status_counts,
        review_count=review_count,
        warning_count=warning_count,
    )


def _capture_tick_detail(db: Session, source_ref: str) -> Optional[CaptureTickDetailResponse]:
    reviews = _capture_tick_reviews_by_source_ref(db)
    for event in list_knowledge_base_events(db, 1000):
        if event.event_type != "capture_session_tick":
            continue
        metadata = _event_metadata(event)
        if metadata.get("source_ref") != source_ref:
            continue
        tick = _capture_tick_result_from_metadata(metadata)
        review = reviews.get(source_ref, {})
        review_status = str(review.get("review_status") or "new")
        review_reason = review_status if review_status != "new" else _automatic_capture_review_reason(metadata)
        corrected_situation = review.get("corrected_situation")
        return CaptureTickDetailResponse(
            tick=tick,
            review_status=review_status,
            review_reason=review_reason,
            review_notes=review.get("notes"),
            corrected_text=review.get("corrected_text"),
            corrected_cards=review.get("corrected_cards") or {},
            corrected_situation=PokerSituation.model_validate(corrected_situation) if corrected_situation else None,
            reviewed_at=review.get("reviewed_at"),
            reviewed_by=review.get("actor"),
            correction_source=review.get("correction_source"),
            expected_best_action=review.get("expected_best_action"),
            expected_action_notes=review.get("expected_action_notes"),
            quality_label=review.get("quality_label"),
        )
    return None


def _capture_tick_reviews_by_source_ref(db: Session) -> Dict[str, Dict[str, Any]]:
    reviews: Dict[str, Dict[str, Any]] = {}
    for event in list_knowledge_base_events(db, 1000):
        if event.event_type != "capture_tick_review":
            continue
        metadata = _event_metadata(event)
        source_ref = str(metadata.get("source_ref") or "")
        if not source_ref or source_ref in reviews:
            continue
        metadata["reviewed_at"] = event.created_at
        reviews[source_ref] = metadata
    return reviews


def _capture_tick_summary(metadata: Dict[str, Any], review_status: str, review_reason: str) -> CaptureTickSummary:
    advisor = metadata.get("advisor_response") or {}
    best_action = advisor.get("best_action") or {}
    return CaptureTickSummary(
        source_ref=str(metadata.get("source_ref") or ""),
        session_id=str(metadata.get("session_id") or ""),
        source=str(metadata.get("source") or "screen_capture_local"),
        screenshot=str(metadata.get("screenshot") or ""),
        captured_at=metadata.get("captured_at") or datetime.utcnow(),
        decision_status=str(metadata.get("decision_status") or "captured"),
        best_action_label=best_action.get("label") or best_action.get("action_type"),
        missing_fields=list(metadata.get("missing_fields") or []),
        warnings_count=len(metadata.get("warnings") or []),
        review_status=review_status,
        review_reason=review_reason,
        inbox_id=metadata.get("inbox_id"),
    )


def _capture_tick_result_from_metadata(metadata: Dict[str, Any]) -> CaptureSessionTickResult:
    return CaptureSessionTickResult.model_validate(
        {
            "session_id": metadata.get("session_id"),
            "source_ref": metadata.get("source_ref"),
            "screenshot": metadata.get("screenshot") or "",
            "captured_at": metadata.get("captured_at") or datetime.utcnow(),
            "text": metadata.get("text") or "",
            "ocr_regions": metadata.get("ocr_regions") or [],
            "card_regions": metadata.get("card_regions") or [],
            "parse_result": metadata.get("parse_result"),
            "situation": metadata.get("situation"),
            "advisor_response": metadata.get("advisor_response"),
            "decision_status": metadata.get("decision_status") or "captured",
            "missing_fields": metadata.get("missing_fields") or [],
            "warnings": metadata.get("warnings") or [],
            "artifacts": metadata.get("artifacts") or [],
            "inbox_id": metadata.get("inbox_id"),
        }
    )


def _automatic_capture_review_reason(metadata: Dict[str, Any]) -> str:
    missing = set(metadata.get("missing_fields") or [])
    warnings = list(metadata.get("warnings") or [])
    advisor = metadata.get("advisor_response") or {}
    status = str(metadata.get("decision_status") or "")
    if "hero_cards" in missing:
        return "needs_template_fix"
    if "board_cards" in missing:
        return "needs_template_fix"
    if any("ocr" in str(warning).lower() for warning in warnings):
        return "needs_region_fix"
    if status == "needs_review" and metadata.get("text"):
        return "needs_parser_fix"
    if advisor.get("status") in {"no_solution", "queued"} or advisor.get("source") == "queued":
        return "needs_solution"
    if advisor.get("source") == "mock_fallback":
        return "needs_solution"
    if status == "recommended" and not warnings:
        return "accepted_candidate"
    return "new"


def _replay_capture_tick_correction(detail: CaptureTickDetailResponse) -> CaptureTickReplayCorrectionResponse:
    warnings: List[str] = []
    corrected_parse_result: Optional[SituationParseResponse] = None
    corrected_situation: Optional[PokerSituation] = detail.corrected_situation

    if corrected_situation is None:
        text = detail.corrected_text or detail.tick.text
        if text:
            parsed = parse_situation_text(text, _defaults_from_tick_situation(detail.tick.situation))
            corrected_parse_result = SituationParseResponse(
                valid=parsed["valid"],
                situation=parsed["situation"],
                confidence=parsed["confidence"],
                confidence_level=parsed["confidence_level"],
                warnings=parsed["warnings"],
                missing_fields=parsed["missing_fields"],
                errors=parsed["errors"],
                parsed_fields=parsed["parsed_fields"],
            )
            corrected_situation = corrected_parse_result.situation
        else:
            warnings.append("No corrected_text or corrected_situation available.")
    else:
        corrected_parse_result = SituationParseResponse(
            valid=True,
            situation=corrected_situation,
            confidence=1.0,
            confidence_level="high",
            warnings=[],
            missing_fields=[],
            errors=[],
            parsed_fields={},
        )

    corrected_advisor: Optional[Dict[str, Any]] = None
    if corrected_situation is not None:
        corrected_advisor = _capture_session_decision_advisor(corrected_situation, {"actor": "capture_replay", "decision": {"allow_mock_fallback": True, "auto_queue": False}})

    diff = _capture_correction_diff(detail.tick, corrected_parse_result, corrected_advisor)
    return CaptureTickReplayCorrectionResponse(
        source_ref=detail.tick.source_ref,
        original_decision_status=detail.tick.decision_status,
        corrected_parse_result=corrected_parse_result,
        corrected_situation=corrected_situation,
        corrected_advisor_response=DecisionAdvisorResponse.model_validate(corrected_advisor) if corrected_advisor else None,
        diff=diff,
        warnings=warnings,
    )


def _capture_correction_diff(
    original: CaptureSessionTickResult,
    corrected_parse: Optional[SituationParseResponse],
    corrected_advisor: Optional[Dict[str, Any]],
) -> CaptureCorrectionDiff:
    original_valid = bool(original.parse_result and original.parse_result.valid)
    corrected_valid = bool(corrected_parse and corrected_parse.valid)
    original_missing = set(original.missing_fields or [])
    corrected_missing = set(corrected_parse.missing_fields if corrected_parse else original_missing)
    original_best = _best_action_key(original.advisor_response.model_dump(mode="json") if original.advisor_response else None)
    corrected_best = _best_action_key(corrected_advisor)
    original_confidence = float(original.parse_result.confidence if original.parse_result else 0.0)
    corrected_confidence = float(corrected_parse.confidence if corrected_parse else 0.0)
    removed = sorted(original_missing - corrected_missing)
    added = sorted(corrected_missing - original_missing)
    score = 0.0
    if corrected_valid and not original_valid:
        score += 50
    score += len(removed) * 10
    score += max(0.0, corrected_confidence - original_confidence) * 25
    if corrected_best and corrected_best != original_best:
        score += 5
    return CaptureCorrectionDiff(
        original_valid=original_valid,
        corrected_valid=corrected_valid,
        original_best_action=original_best,
        corrected_best_action=corrected_best,
        missing_fields_removed=removed,
        missing_fields_added=added,
        confidence_delta=round(corrected_confidence - original_confidence, 4),
        recommendation_changed=bool(original_best != corrected_best),
        improvement_score=round(min(score, 100), 2),
    )


def _best_action_key(advisor: Optional[Dict[str, Any]]) -> Optional[str]:
    if not advisor:
        return None
    action = advisor.get("best_action") or {}
    return action.get("action_type") or action.get("label")


def _defaults_from_tick_situation(situation: Optional[PokerSituation]) -> Dict[str, Any]:
    if situation is None:
        return {"street": "flop", "hero_position": "BTN", "villain_position": "BB", "small_blind": 0.5, "big_blind": 1.0}
    hero = situation.players[situation.hero_seat] if 0 <= situation.hero_seat < len(situation.players) else None
    villain = next((player for player in situation.players if player.seat != situation.hero_seat), None)
    return {
        "hero_position": hero.position if hero else None,
        "villain_position": villain.position if villain else None,
        "hero_stack": hero.stack if hero else None,
        "villain_stack": villain.stack if villain else None,
        "pot_size": situation.pot_size,
        "to_call": situation.current_bet,
        "street": situation.street.value,
        "small_blind": situation.small_blind,
        "big_blind": situation.big_blind,
        "ante": situation.ante,
    }


def _feedback_task_type_from_review(reason: str) -> str:
    return {
        "needs_region_fix": "capture_region_fix",
        "needs_template_fix": "card_template_needed",
        "needs_parser_fix": "parser_rule_needed",
        "needs_solution": "solution_needed",
        "accepted": "quality_sample",
        "accepted_candidate": "quality_sample",
    }.get(reason, "parser_rule_needed")


def _feedback_task_suggestion(task_type: str) -> str:
    return {
        "capture_region_fix": "Adjust capture region coordinates or OCR preprocessing for this table layout.",
        "card_template_needed": "Add or improve rank/suit templates for the failed card region.",
        "parser_rule_needed": "Add parser rules or corrected text examples for this situation format.",
        "solution_needed": "Add this spot or a nearby branch to the solved knowledge base.",
        "quality_sample": "Keep this tick as a known-good capture quality sample.",
    }.get(task_type, "Review this capture tick.")


def _capture_feedback_task_from_event(event, metadata: Dict[str, Any], task_id: Optional[int] = None) -> CaptureFeedbackTaskRead:
    return CaptureFeedbackTaskRead(
        task_id=task_id or event.id,
        source_ref=str(metadata.get("source_ref") or ""),
        task_type=str(metadata.get("task_type") or "parser_rule_needed"),
        status=str(metadata.get("status") or event.status or "open"),
        priority=int(metadata.get("priority") or 50),
        reason=str(metadata.get("reason") or ""),
        suggested_action=str(metadata.get("suggested_action") or ""),
        payload=dict(metadata.get("payload") or {}),
        created_at=event.created_at,
        updated_at=event.created_at if event.event_type == "capture_feedback_task_status" else None,
        actor=metadata.get("actor"),
    )


def _list_capture_feedback_tasks(
    db: Session,
    *,
    task_type: Optional[str] = None,
    status: Optional[str] = None,
    priority_min: Optional[int] = None,
    source_ref: Optional[str] = None,
    limit: int = 50,
) -> List[CaptureFeedbackTaskRead]:
    latest_status: Dict[int, Dict[str, Any]] = {}
    status_events: Dict[int, Any] = {}
    tasks: List[CaptureFeedbackTaskRead] = []
    events = list_knowledge_base_events(db, 1000)
    for event in events:
        if event.event_type != "capture_feedback_task_status":
            continue
        metadata = _event_metadata(event)
        parent_id = metadata.get("parent_task_id")
        if isinstance(parent_id, int) and parent_id not in latest_status:
            latest_status[parent_id] = metadata
            status_events[parent_id] = event
    for event in events:
        if event.event_type != "capture_feedback_task":
            continue
        metadata = _event_metadata(event)
        merged = {**metadata, **latest_status.get(event.id, {})}
        task = _capture_feedback_task_from_event(status_events.get(event.id, event), merged, task_id=event.id)
        if task_type and task.task_type != task_type:
            continue
        if status and task.status != status:
            continue
        if priority_min is not None and task.priority < priority_min:
            continue
        if source_ref and task.source_ref != source_ref:
            continue
        tasks.append(task)
        if len(tasks) >= max(1, min(limit, 200)):
            break
    return tasks


def _regression_case_type_from_review(detail: CaptureTickDetailResponse) -> str:
    if detail.review_reason == "needs_template_fix" or detail.quality_label == "bad_cards":
        return "card_regression"
    if detail.review_reason == "needs_solution" or detail.quality_label == "missing_solution":
        return "advisor_regression"
    if detail.review_status == "accepted" or detail.quality_label == "good_capture":
        return "capture_quality_sample"
    return "parser_regression"


def _cards_by_region(regions: List[Any]) -> Dict[str, List[str]]:
    cards: Dict[str, List[str]] = {}
    for region in regions:
        data = region.model_dump(mode="json") if hasattr(region, "model_dump") else dict(region)
        cards[str(data.get("region_id") or "")] = list(data.get("cards") or [])
    return {key: value for key, value in cards.items() if key}


def _capture_regression_case_from_event(event, metadata: Dict[str, Any]) -> CaptureRegressionCaseRead:
    expected_situation = metadata.get("expected_situation")
    return CaptureRegressionCaseRead(
        case_id=str(metadata.get("case_id") or ""),
        source_ref=str(metadata.get("source_ref") or ""),
        case_type=str(metadata.get("case_type") or "parser_regression"),
        quality_label=metadata.get("quality_label"),
        input_text=str(metadata.get("input_text") or ""),
        expected_situation=PokerSituation.model_validate(expected_situation) if expected_situation else None,
        expected_cards=dict(metadata.get("expected_cards") or {}),
        expected_best_action=metadata.get("expected_best_action"),
        expected_missing_fields=list(metadata.get("expected_missing_fields") or []),
        expected_valid=bool(metadata.get("expected_valid", True)),
        tags=list(metadata.get("tags") or []),
        created_at=event.created_at,
        created_by=metadata.get("created_by"),
    )


def _list_capture_regression_cases(
    db: Session,
    *,
    case_type: Optional[str] = None,
    quality_label: Optional[str] = None,
    source_ref: Optional[str] = None,
    tag: Optional[str] = None,
    limit: int = 50,
) -> List[CaptureRegressionCaseRead]:
    cases: List[CaptureRegressionCaseRead] = []
    seen: set[str] = set()
    for event in list_knowledge_base_events(db, 1000):
        if event.event_type != "capture_regression_case":
            continue
        metadata = _event_metadata(event)
        case = _capture_regression_case_from_event(event, metadata)
        if not case.case_id or case.case_id in seen:
            continue
        if case_type and case.case_type != case_type:
            continue
        if quality_label and case.quality_label != quality_label:
            continue
        if source_ref and case.source_ref != source_ref:
            continue
        if tag and tag not in case.tags:
            continue
        seen.add(case.case_id)
        cases.append(case)
        if len(cases) >= max(1, min(limit, 200)):
            break
    return cases


def _run_capture_regression_case(case: CaptureRegressionCaseRead) -> CaptureRegressionCaseRunResponse:
    checks: List[CaptureRegressionCheck] = []
    failures: List[str] = []
    actual_parse: Optional[SituationParseResponse] = None
    actual_advisor: Optional[DecisionAdvisorResponse] = None

    if case.case_type in {"parser_regression", "advisor_regression", "capture_quality_sample"}:
        parsed = parse_situation_text(case.input_text, _defaults_from_tick_situation(case.expected_situation))
        actual_parse = SituationParseResponse(
            valid=parsed["valid"],
            situation=parsed["situation"],
            confidence=parsed["confidence"],
            confidence_level=parsed["confidence_level"],
            warnings=parsed["warnings"],
            missing_fields=parsed["missing_fields"],
            errors=parsed["errors"],
            parsed_fields=parsed["parsed_fields"],
        )
        _add_regression_check(checks, failures, "valid", case.expected_valid, actual_parse.valid)
        if case.expected_situation and actual_parse.situation:
            _compare_situation_fields(checks, failures, case.expected_situation, actual_parse.situation)
        if case.expected_missing_fields:
            _add_regression_check(checks, failures, "missing_fields", sorted(case.expected_missing_fields), sorted(actual_parse.missing_fields))

    if case.case_type == "card_regression":
        _add_regression_check(checks, failures, "expected_cards_present", True, bool(case.expected_cards))

    if case.case_type == "advisor_regression" and (case.expected_situation or (actual_parse and actual_parse.situation)):
        situation = case.expected_situation or actual_parse.situation
        advisor = _capture_session_decision_advisor(situation, {"actor": "regression", "decision": {"allow_mock_fallback": True, "auto_queue": False}})
        actual_advisor = DecisionAdvisorResponse.model_validate(advisor)
        if case.expected_best_action:
            _add_regression_check(checks, failures, "best_action", case.expected_best_action, _best_action_key(advisor))

    passed = all(check.passed for check in checks) if checks else False
    return CaptureRegressionCaseRunResponse(case_id=case.case_id, passed=passed, checks=checks, actual_parse_result=actual_parse, actual_advisor_response=actual_advisor, failures=failures)


def _compare_situation_fields(checks: List[CaptureRegressionCheck], failures: List[str], expected: PokerSituation, actual: PokerSituation) -> None:
    _add_regression_check(checks, failures, "hero_cards", expected.hero_cards, actual.hero_cards)
    _add_regression_check(checks, failures, "board_cards", expected.board_cards, actual.board_cards)
    _add_regression_check(checks, failures, "street", expected.street.value, actual.street.value)
    _add_regression_check(checks, failures, "pot_size", float(expected.pot_size), float(actual.pot_size))
    _add_regression_check(checks, failures, "to_call", float(expected.current_bet), float(actual.current_bet))
    exp_hero = expected.players[expected.hero_seat].position
    act_hero = actual.players[actual.hero_seat].position
    _add_regression_check(checks, failures, "hero_position", exp_hero, act_hero)


def _add_regression_check(checks: List[CaptureRegressionCheck], failures: List[str], name: str, expected: Any, actual: Any) -> None:
    passed = expected == actual
    checks.append(CaptureRegressionCheck(name=name, passed=passed, expected=expected, actual=actual))
    if not passed:
        failures.append(f"{name}: expected {expected}, got {actual}")


def _record_capture_regression_run(db: Session, result: CaptureRegressionCaseRunResponse) -> None:
    _record_kb_event(
        db,
        event_type="capture_regression_run",
        status="passed" if result.passed else "failed",
        message=f"Capture regression {result.case_id}: {'passed' if result.passed else 'failed'}.",
        metadata=jsonable_encoder(result.model_dump(mode="json")),
    )


def _export_capture_regression_cases(
    cases: List[CaptureRegressionCaseRead],
    *,
    target_dir: str,
    overwrite: bool = False,
) -> CaptureRegressionExportResponse:
    root = Path(__file__).resolve().parents[3]
    target = Path(target_dir)
    if not target.is_absolute():
        target = root / target
    target = target.resolve()
    if not str(target).startswith(str(root.resolve())):
        raise ValueError("target_dir must stay inside project root")
    target.mkdir(parents=True, exist_ok=True)

    files: List[str] = []
    warnings: List[str] = []
    skipped = 0
    exported = 0
    for case in cases:
        path = target / f"{case.case_id}.json"
        if path.exists() and not overwrite:
            skipped += 1
            warnings.append(f"Skipped existing fixture: {path.name}")
            continue
        payload = jsonable_encoder(case.model_dump(mode="json"))
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        exported += 1
        try:
            files.append(str(path.relative_to(root)))
        except ValueError:
            files.append(str(path))
    return CaptureRegressionExportResponse(exported_count=exported, skipped_count=skipped, files=files, warnings=warnings)


REGRESSION_GATE_SETTINGS = {
    "min_parser_cases": 1,
    "min_card_cases": 0,
    "min_advisor_cases": 0,
    "min_pass_rate": 0.8,
    "max_unrun_cases": 5,
    "stale_after_days": 30,
    "critical_tags": ["critical"],
}


def _build_capture_regression_inventory(db: Session) -> CaptureRegressionInventoryResponse:
    cases = _list_capture_regression_cases(db, limit=1000)
    latest_runs = _latest_capture_regression_runs(db)
    cases_by_type: Dict[str, int] = {}
    cases_by_quality: Dict[str, int] = {}
    cases_by_tag: Dict[str, int] = {}
    for case in cases:
        cases_by_type[case.case_type] = cases_by_type.get(case.case_type, 0) + 1
        if case.quality_label:
            cases_by_quality[case.quality_label] = cases_by_quality.get(case.quality_label, 0) + 1
        for tag in case.tags:
            cases_by_tag[tag] = cases_by_tag.get(tag, 0) + 1
    created_dates = [case.created_at for case in cases]
    run_items = list(latest_runs.values())
    passed = sum(1 for item in run_items if item.get("passed"))
    failed_case_ids = sorted([case_id for case_id, item in latest_runs.items() if not item.get("passed")])
    stale_case_ids = [case.case_id for case in cases if case.case_id not in latest_runs]
    return CaptureRegressionInventoryResponse(
        total_cases=len(cases),
        cases_by_type=cases_by_type,
        cases_by_quality=cases_by_quality,
        cases_by_tag=cases_by_tag,
        newest_case_at=max(created_dates) if created_dates else None,
        oldest_case_at=min(created_dates) if created_dates else None,
        recent_run_count=len(run_items),
        recent_pass_rate=round(passed / len(run_items), 4) if run_items else 0.0,
        failed_case_ids=failed_case_ids,
        stale_case_ids=stale_case_ids,
    )


def _build_capture_regression_quality_gate(db: Session) -> CaptureRegressionQualityGateResponse:
    inventory = _build_capture_regression_inventory(db)
    settings = REGRESSION_GATE_SETTINGS
    checks: List[CaptureQualityGateCheck] = []
    _gate_check(checks, "parser_cases", settings["min_parser_cases"], inventory.cases_by_type.get("parser_regression", 0), "Parser regression coverage")
    _gate_check(checks, "card_cases", settings["min_card_cases"], inventory.cases_by_type.get("card_regression", 0), "Card regression coverage")
    _gate_check(checks, "advisor_cases", settings["min_advisor_cases"], inventory.cases_by_type.get("advisor_regression", 0), "Advisor regression coverage")
    _gate_check(checks, "recent_runs", 1, inventory.recent_run_count, "At least one recent regression run")
    checks.append(
        CaptureQualityGateCheck(
            name="pass_rate",
            status="pass" if inventory.recent_pass_rate >= settings["min_pass_rate"] else "fail",
            expected=settings["min_pass_rate"],
            actual=inventory.recent_pass_rate,
            message="Recent regression pass rate",
        )
    )
    stale_count = len(inventory.stale_case_ids)
    checks.append(
        CaptureQualityGateCheck(
            name="unrun_cases",
            status="pass" if stale_count <= settings["max_unrun_cases"] else "warning",
            expected=settings["max_unrun_cases"],
            actual=stale_count,
            message="Cases without a stored run",
        )
    )
    blocking = [check.message for check in checks if check.status == "fail"]
    warnings = [check.message for check in checks if check.status == "warning"]
    failed = len(blocking)
    warned = len(warnings)
    status = "fail" if failed else "warning" if warned else "pass"
    score = max(0.0, 100.0 - failed * 25.0 - warned * 10.0)
    recommendation = _quality_gate_recommendation(status, blocking, warnings)
    return CaptureRegressionQualityGateResponse(status=status, score=score, checks=checks, recommendation=recommendation, blocking_failures=blocking, warnings=warnings)


def _gate_check(checks: List[CaptureQualityGateCheck], name: str, expected: int, actual: int, message: str) -> None:
    checks.append(CaptureQualityGateCheck(name=name, status="pass" if actual >= expected else "warning" if actual > 0 else "fail", expected=expected, actual=actual, message=message))


def _quality_gate_recommendation(status: str, blocking: List[str], warnings: List[str]) -> str:
    if status == "pass":
        return "Regression gate is healthy; changes to parser/capture logic can proceed with normal caution."
    if blocking:
        return f"Fix blocking regression issues before continuing: {', '.join(blocking)}."
    return f"Gate has warnings; improve coverage or run missing cases: {', '.join(warnings)}."


def _latest_capture_regression_runs(db: Session) -> Dict[str, Dict[str, Any]]:
    latest: Dict[str, Dict[str, Any]] = {}
    for event in list_knowledge_base_events(db, 1000):
        if event.event_type != "capture_regression_run":
            continue
        metadata = _event_metadata(event)
        case_id = str(metadata.get("case_id") or "")
        if not case_id or case_id in latest:
            continue
        metadata["run_at"] = event.created_at
        latest[case_id] = metadata
    return latest


def _capture_regression_failures(db: Session, limit: int = 50) -> List[CaptureRegressionFailureItem]:
    cases_by_id = {case.case_id: case for case in _list_capture_regression_cases(db, limit=1000)}
    items: List[CaptureRegressionFailureItem] = []
    for case_id, run in _latest_capture_regression_runs(db).items():
        if run.get("passed"):
            continue
        case = cases_by_id.get(case_id)
        if case is None:
            continue
        items.append(
            CaptureRegressionFailureItem(
                case_id=case_id,
                case_type=case.case_type,
                source_ref=case.source_ref,
                failures=list(run.get("failures") or []),
                last_run_at=run.get("run_at") or datetime.utcnow(),
                suggested_fix=_regression_failure_suggested_fix(case.case_type),
            )
        )
        if len(items) >= limit:
            break
    return items


def _regression_failure_suggested_fix(case_type: str) -> str:
    return {
        "parser_regression": "Update parser rules or corrected text fixtures.",
        "card_regression": "Update card templates or card region calibration.",
        "advisor_regression": "Add or validate the expected solved spot in the knowledge base.",
        "capture_quality_sample": "Review capture regions and expected fields.",
    }.get(case_type, "Review this regression case.")


def _capture_session_decision_advisor(situation: PokerSituation, config: Dict[str, Any]) -> Dict[str, Any]:
    decision_config = dict(config.get("decision") or {})
    payload = DecisionAdvisorRequest(
        situation=PokerSituation.model_validate(situation),
        actor=str(config.get("actor") or "capture_session"),
        request_label=f"capture_session:{config.get('table_id', 'table')}",
        auto_queue=bool(decision_config.get("auto_queue", False)),
        allow_mock_fallback=bool(decision_config.get("allow_mock_fallback", True)),
        allow_similar=bool(decision_config.get("allow_similar", True)),
        queue_if_similar=bool(decision_config.get("queue_if_similar", False)),
        min_similarity=float(decision_config.get("min_similarity", 0.65)),
        solver_kind=str(decision_config.get("solver_kind") or "fake_external_solver"),
        config_name=str(decision_config.get("config_name") or "realtime-capture"),
    )
    db = SessionLocal()
    try:
        answer = real_answer(
            RealAnswerRequest(
                situation=payload.situation,
                settings=payload.settings,
                solver_kind=payload.solver_kind,
                solver_version=payload.solver_version,
                config_name=payload.config_name,
                auto_queue=payload.auto_queue,
                allow_mock_fallback=payload.allow_mock_fallback,
                allow_similar=payload.allow_similar,
                queue_if_similar=payload.queue_if_similar,
                min_similarity=payload.min_similarity,
            ),
            db,
        )
        normalized_spot = asdict(normalize_situation(payload.situation, payload.settings))
        response = _build_decision_advisor_response(payload, answer, normalized_spot)
        event = _record_decision_advisor_event(db, payload, response)
        return response.model_copy(update={"decision_id": event.id}).model_dump(mode="json")
    finally:
        db.close()


def _build_inbox_response(payload: SituationInboxRequest) -> SituationInboxResponse:
    warnings: List[str] = []
    parse_result: Optional[SituationParseResponse] = None
    situation = payload.situation
    status = "received"

    if payload.mode in {"text", "hybrid"}:
        if not payload.text:
            warnings.append("Text payload is empty.")
            status = "invalid"
        elif payload.auto_parse:
            parsed = parse_situation_text(payload.text, payload.defaults.model_dump(mode="json", exclude_none=True))
            parse_result = SituationParseResponse(
                valid=parsed["valid"],
                situation=parsed["situation"],
                confidence=parsed["confidence"],
                confidence_level=parsed["confidence_level"],
                warnings=parsed["warnings"],
                missing_fields=parsed["missing_fields"],
                errors=parsed["errors"],
                parsed_fields=parsed["parsed_fields"],
            )
            warnings.extend(parse_result.warnings)
            if parse_result.valid and parse_result.situation is not None:
                situation = situation or parse_result.situation
                status = "parsed"
            else:
                status = "invalid"
        else:
            status = "received"

    if payload.mode == "structured":
        if payload.situation is None:
            warnings.append("Structured inbox requires situation.")
            status = "invalid"
        else:
            status = "parsed"

    if payload.mode == "hybrid" and payload.situation is not None:
        status = "parsed"

    valid = situation is not None and status == "parsed"
    normalized_spot = asdict(normalize_situation(situation)) if valid and situation is not None else {}
    spot_id = build_spot_id(situation) if valid and situation is not None else None
    return SituationInboxResponse(
        inbox_id=0,
        status=status,
        source=payload.source,
        source_ref=payload.source_ref,
        mode=payload.mode,
        valid=valid,
        situation=situation,
        parse_result=parse_result,
        warnings=list(dict.fromkeys(warnings)),
        external_artifacts=payload.external_artifacts,
        normalized_spot=normalized_spot,
        spot_id=spot_id,
        created_at=datetime.utcnow(),
    )


def _find_duplicate_inbox_event(db: Session, payload: SituationInboxRequest) -> Optional[object]:
    fingerprint = _inbox_fingerprint(payload)
    for event in list_decision_inbox_events(db, 200, source=payload.source):
        metadata = _event_metadata(event)
        if payload.source_ref and metadata.get("source_ref") == payload.source_ref:
            return event
        if not payload.source_ref and metadata.get("fingerprint") == fingerprint:
            return event
    return None


def _inbox_fingerprint(payload: SituationInboxRequest) -> str:
    raw = {
        "source": payload.source,
        "mode": payload.mode,
        "text": payload.text,
        "situation": payload.situation.model_dump(mode="json") if payload.situation else None,
    }
    encoded = json.dumps(raw, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _record_decision_inbox_event(
    db: Session,
    payload: SituationInboxRequest,
    response: SituationInboxResponse,
) -> object:
    metadata = {
        "actor": _normalize_manual_action_actor(payload.actor),
        "source": payload.source,
        "source_ref": payload.source_ref,
        "mode": payload.mode,
        "status": response.status,
        "valid": response.valid,
        "fingerprint": _inbox_fingerprint(payload),
        "text": payload.text,
        "situation": response.situation.model_dump(mode="json") if response.situation else None,
        "parse_result": response.parse_result.model_dump(mode="json") if response.parse_result else None,
        "warnings": response.warnings,
        "external_artifacts": response.external_artifacts,
        "normalized_spot": response.normalized_spot,
        "spot_id": response.spot_id,
    }
    return _record_kb_event(
        db,
        event_type="decision_situation_inbox_received",
        status=response.status,
        message=f"Inbox {payload.source}/{payload.source_ref or 'no-ref'}: {response.status}.",
        metadata=metadata,
    )


def _inbox_item_from_event(event) -> SituationInboxItem:
    metadata = _event_metadata(event)
    parse_result = None
    if isinstance(metadata.get("parse_result"), dict):
        try:
            parse_result = SituationParseResponse.model_validate(metadata["parse_result"])
        except ValidationError:
            parse_result = None
    situation = None
    if isinstance(metadata.get("situation"), dict):
        try:
            situation = PokerSituation.model_validate(metadata["situation"])
        except ValidationError:
            situation = None
    return SituationInboxItem(
        inbox_id=event.id,
        status=str(metadata.get("status") or event.status),
        source=str(metadata.get("source") or "unknown"),
        source_ref=metadata.get("source_ref") if isinstance(metadata.get("source_ref"), str) else None,
        mode=str(metadata.get("mode") or "text"),
        valid=bool(metadata.get("valid")),
        situation=situation,
        parse_result=parse_result,
        warnings=metadata.get("warnings") if isinstance(metadata.get("warnings"), list) else [],
        external_artifacts=metadata.get("external_artifacts") if isinstance(metadata.get("external_artifacts"), list) else [],
        normalized_spot=metadata.get("normalized_spot") if isinstance(metadata.get("normalized_spot"), dict) else {},
        spot_id=metadata.get("spot_id") if isinstance(metadata.get("spot_id"), str) else None,
        created_at=event.created_at,
    )


def _record_manual_action_event(db: Session, payload: KnowledgeBaseManualActionEventRequest) -> object:
    expected_text = "PROMOTE" if payload.action == "candidate_promote" else "RUN"
    if payload.require_text != expected_text:
        raise HTTPException(status_code=400, detail=f"Manual action requires {expected_text} confirmation text")
    if payload.action == "candidate_promote" and not payload.candidate_id:
        raise HTTPException(status_code=400, detail="candidate_id is required for candidate_promote")
    if payload.action == "candidate_build_run" and not payload.candidate_id:
        raise HTTPException(status_code=400, detail="candidate_id is required for candidate_build_run")
    if payload.action == "build_run" and not payload.build_id:
        raise HTTPException(status_code=400, detail="build_id is required for build_run")

    related_build_id = payload.build_id
    if payload.action in {"candidate_promote", "candidate_build_run"} and payload.candidate_id:
        candidate = get_branch_candidate(db, payload.candidate_id)
        if candidate and not related_build_id:
            related_build_id = candidate.promoted_build_id

    event_type = {
        "candidate_promote": "candidate_manual_promote_confirmed",
        "candidate_build_run": "candidate_manual_build_run_confirmed",
        "build_run": "manual_build_run_confirmed",
    }[payload.action]
    actor = _normalize_manual_action_actor(payload.actor)
    message = payload.message or f"Manual {payload.action} confirmed by {actor}."
    metadata = {
        "action": payload.action,
        "actor": actor,
        "candidate_id": payload.candidate_id,
        "build_id": payload.build_id,
        "from_approval": payload.from_approval,
        "from_candidate": payload.from_candidate,
        "mode": payload.mode,
        "max_items": payload.max_items,
        "require_text": payload.require_text,
        "checks": payload.checks,
        "source": "detail_page_confirmation",
    }
    return _record_kb_event(
        db,
        event_type,
        build_id=payload.build_id,
        related_build_id=related_build_id,
        status="ok",
        message=message,
        metadata=metadata,
    )


def _normalize_manual_action_actor(actor: Optional[str]) -> str:
    value = (actor or "").strip()
    return value or "unknown_operator"


def _record_primary_audit_event(db: Session, audit: KnowledgeBasePrimaryAuditResponse) -> None:
    _record_kb_event(
        db,
        "primary_audit",
        build_id=audit.primary_build_id,
        related_build_id=audit.previous_primary_build_ids[0] if audit.previous_primary_build_ids else None,
        status=audit.status,
        message=audit.recommendation,
        metadata={
            "check_counts": {
                "ok": len([check for check in audit.checks if check.status == "ok"]),
                "warning": len([check for check in audit.checks if check.status == "warning"]),
                "broken": len([check for check in audit.checks if check.status == "broken"]),
            },
            "compare_recommendation": audit.compare_to_previous.recommendation if audit.compare_to_previous else None,
        },
    )


def _is_kb_smoke_run(payload: KnowledgeBaseBuildRunRequest) -> bool:
    return payload.max_items <= 3 and payload.stop_on_error


def _is_kb_controlled_chunk_run(payload: KnowledgeBaseBuildRunRequest) -> bool:
    return payload.max_items > 3


def _record_kb_chunk_started_event(db: Session, build, payload: KnowledgeBaseBuildRunRequest, before_coverage: Dict[str, object]) -> None:
    _record_kb_event(
        db,
        "expansion_chunk_started",
        build_id=build.build_id,
        status="running",
        message=f"Controlled chunk started for {build.scope_id}.",
        metadata={
            "scope_id": build.scope_id,
            "batch_id": build.batch_id,
            "chunk_size": payload.max_items,
            "retry_failed": payload.retry_failed,
            "stop_on_error": payload.stop_on_error,
            "solved_before": int(before_coverage.get("solved_count", 0)),
            "failed_before": int(before_coverage.get("failed_count", 0)),
        },
    )


def _kb_build_status_from_batch(batch) -> str:
    if batch.status == "done":
        return "completed"
    if batch.status == "failed":
        return "failed"
    if batch.status == "warning":
        return "warning"
    if batch.queued_count > 0 and batch.running_count == 0 and batch.failed_count == 0:
        return "queued"
    return batch.status


def _record_kb_chunk_result_event(
    db: Session,
    build,
    payload: KnowledgeBaseBuildRunRequest,
    before_coverage: Dict[str, object],
    after_coverage: Dict[str, object],
) -> None:
    readiness = _build_kb_readiness(db, build)
    failed_before = int(before_coverage.get("failed_count", 0))
    failed_after = int(after_coverage.get("failed_count", 0))
    solved_before = int(before_coverage.get("solved_count", 0))
    solved_after = int(after_coverage.get("solved_count", 0))
    completed = readiness.completed_count
    chunk_passed = (
        failed_after == failed_before
        and readiness.warning_count == 0
        and readiness.ev_backed_count >= completed
        and readiness.recommendation in {"continue", "ready_for_activation"}
    )
    event_type = "expansion_chunk_passed" if chunk_passed else "expansion_chunk_failed"
    _record_kb_event(
        db,
        event_type,
        build_id=build.build_id,
        status="passed" if chunk_passed else "failed",
        message=readiness.message,
        metadata={
            "scope_id": build.scope_id,
            "batch_id": build.batch_id,
            "chunk_size": payload.max_items,
            "solved_before": solved_before,
            "solved_after": solved_after,
            "failed_before": failed_before,
            "failed_after": failed_after,
            "validated_count": readiness.validated_count,
            "ev_backed_count": readiness.ev_backed_count,
            "remaining_count": readiness.remaining_count,
            "recommendation": readiness.recommendation,
        },
    )
    if chunk_passed and readiness.can_activate:
        _record_kb_event(
            db,
            "expansion_completed",
            build_id=build.build_id,
            status="ready_for_activation",
            message="Expansion build is fully solved, validated, and EV-backed.",
            metadata={
                "scope_id": build.scope_id,
                "planned_count": readiness.planned_count,
                "validated_count": readiness.validated_count,
                "ev_backed_count": readiness.ev_backed_count,
                "failed_count": readiness.failed_count,
            },
        )


def _record_kb_smoke_result_event(db: Session, build, before_coverage: Dict[str, object], after_coverage: Dict[str, object]) -> None:
    readiness = _build_kb_readiness(db, build)
    completed = readiness.completed_count
    smoke_passed = (
        readiness.failed_count == 0
        and readiness.warning_count == 0
        and readiness.ev_backed_count >= completed
        and readiness.recommendation in {"continue", "ready_for_activation"}
    )
    event_type = "expansion_smoke_passed" if smoke_passed else "expansion_smoke_failed"
    _record_kb_event(
        db,
        event_type,
        build_id=build.build_id,
        status="passed" if smoke_passed else "failed",
        message=readiness.message,
        metadata={
            "scope_id": build.scope_id,
            "batch_id": build.batch_id,
            "solved_before": int(before_coverage.get("solved_count", 0)),
            "solved_after": int(after_coverage.get("solved_count", 0)),
            "failed_before": int(before_coverage.get("failed_count", 0)),
            "failed_after": int(after_coverage.get("failed_count", 0)),
            "validated_count": readiness.validated_count,
            "ev_backed_count": readiness.ev_backed_count,
            "recommendation": readiness.recommendation,
        },
    )


def _add_audit_check(checks: list[KnowledgeBaseAuditCheck], name: str, status: str, message: str) -> None:
    checks.append(KnowledgeBaseAuditCheck(name=name, status=status, message=message))


def _finish_primary_audit(
    primary_build_id: Optional[str],
    previous_primary_build_ids: List[str],
    checks: List[KnowledgeBaseAuditCheck],
    compare: Optional[KnowledgeBaseBuildCompareResponse],
    samples: List[KnowledgeBaseRealAnswerSample],
) -> KnowledgeBasePrimaryAuditResponse:
    if any(check.status == "broken" for check in checks):
        status = "broken"
        recommendation = "Rollback or pause expansion before continuing."
    elif any(check.status == "warning" for check in checks):
        status = "warning"
        recommendation = "Review warnings before the next expansion."
    else:
        status = "healthy"
        recommendation = "Primary is healthy; future expansion can proceed."
    return KnowledgeBasePrimaryAuditResponse(
        status=status,
        primary_build_id=primary_build_id,
        previous_primary_build_ids=previous_primary_build_ids,
        checks=checks,
        recommendation=recommendation,
        compare_to_previous=compare,
        sample_real_answer_results=samples,
    )


def _sample_real_answers_for_build(db: Session, build, limit: int, exclude_spot_ids: Optional[set[str]] = None) -> List[KnowledgeBaseRealAnswerSample]:
    exclude_spot_ids = exclude_spot_ids or set()
    items = [item for item in (list_spot_pack_items(db, build.pack_id) if build.pack_id else []) if item.spot_id not in exclude_spot_ids]
    if len(items) > limit:
        indexes = sorted(set([0, len(items) // 2, len(items) - 1]))[:limit]
        items = [items[index] for index in indexes]
    else:
        items = items[:limit]
    samples: list[KnowledgeBaseRealAnswerSample] = []
    config = get_solver_config_version(db, build.config_id)
    for item in items:
        spot = get_spot_definition(db, item.spot_id)
        solution = get_solution_record(db, build_solution_id(item.spot_id, build.config_id))
        if spot is None or config is None or solution is None:
            samples.append(KnowledgeBaseRealAnswerSample(spot_id=item.spot_id, build_id=build.build_id, status="missing", source="none"))
            continue
        situation = PokerSituation.model_validate(json.loads(spot.situation_json))
        settings = SolverSettings.model_validate_json(config.settings_json)
        requested_config = create_or_get_solver_config_version(
            db,
            settings,
            "primary-audit",
            config.solver_kind,
            config.solver_version,
        )
        best = _best_ready_solution_for_spot(db, item.spot_id, requested_config, _archived_only_solution_ids(db))
        best_config = get_solver_config_version(db, best.config_id) if best else None
        analysis = DecisionAnalysis.model_validate(json.loads(best.analysis_json)) if best and best.analysis_json else None
        recommendation = build_real_recommendation(analysis, "ready", "library") if analysis else None
        samples.append(
            KnowledgeBaseRealAnswerSample(
                spot_id=item.spot_id,
                build_id=build.build_id,
                status="ready" if best else "no_solution",
                source="library" if best else "none",
                solver_kind=best_config.solver_kind if best_config else None,
                quality_status=best.quality_status if best else None,
                ev_source=best.ev_source if best else None,
                has_recommendation=bool(recommendation and recommendation.recommended_action),
            )
        )
    return samples


def _count_many(target: Dict[str, int], values: List[str]) -> None:
    for value in values:
        target[value] = target.get(value, 0) + 1


def _grade_drill_answer(detail: SolutionDetailResponse, selected_action: str, selected_amount: Optional[float]) -> tuple:
    recommended = detail.recommended_action
    if recommended is None:
        return None, None, None, "Решение для этого спота еще не сохранено, ответ не оценивается."
    expected_action = recommended.action_type.value
    expected_amount = recommended.amount
    action_matches = selected_action == expected_action
    amount_matches = True
    if expected_amount and expected_amount > 0:
        if selected_amount is None:
            amount_matches = False
        else:
            amount_matches = abs(selected_amount - expected_amount) <= max(expected_amount * 0.15, 0.25)
    is_correct = action_matches and amount_matches
    if is_correct:
        return True, expected_action, expected_amount, "Верно: действие совпадает с solver-рекомендацией."
    if action_matches:
        return False, expected_action, expected_amount, "Действие совпало, но размер отличается от solver-рекомендации."
    return False, expected_action, expected_amount, "Действие отличается от solver-рекомендации."


def _study_context_labels(detail: SolutionDetailResponse) -> tuple:
    tags = detail.pack_context.tags if detail.pack_context else {}
    action_line = str((tags.get("action_line") or ["unknown"])[0]) if isinstance(tags.get("action_line"), list) else "unknown"
    range_profile = str(tags.get("range_profile") or "unknown")
    return detail.spot.street, action_line, range_profile


def _build_drill_recommendation_item(
    mark,
    detail: SolutionDetailResponse,
    street: str,
    action_line: str,
    range_profile: str,
    events: List[object],
    in_leak_group: bool,
) -> tuple:
    score = 0.0
    reasons = []
    reason_codes = []
    mark_weights = {"mistake": 50, "hard": 35, "review": 20, "favorite": 10}
    score += mark_weights.get(mark.mark_type, 0)
    if mark.mark_type == "mistake":
        reasons.append("ошибка")
        reason_codes.append("mistake")
    elif mark.mark_type == "hard":
        reasons.append("сложный спот")
        reason_codes.append("hard")
    elif mark.mark_type == "review":
        reasons.append("отмечено на повторение")
        reason_codes.append("review")
    elif mark.mark_type == "favorite":
        reasons.append("избранный спот")
        reason_codes.append("favorite")

    if mark.status == "open":
        score += 20
        reason_codes.append("open")
    elif mark.status == "snoozed":
        score += 5
        reason_codes.append("snoozed")
    elif mark.status == "done":
        score -= 20
        reason_codes.append("done")

    if _study_mark_due_now(mark):
        score += 30
        reasons.append("пора повторить")
        reason_codes.append("due")
    if (mark.review_count or 0) == 0:
        score += 15
        reasons.append("еще не повторялся")
        reason_codes.append("new")
    if any(event.action == "again" for event in events):
        score += 20
        reasons.append("недавно отправлялся на Again")
        reason_codes.append("again")
    if in_leak_group:
        score += 25
        reasons.append(f"в проблемной группе {street} / {action_line}")
        reason_codes.append("leak_group")

    if not reasons:
        reasons.append("подходит для планового drill")
        reason_codes.append("scheduled")

    return (
        DrillRecommendationItem(
            spot_id=mark.spot_id,
            config_id=mark.config_id,
            mark_id=mark.id,
            priority_score=round(score, 2),
            reason=", ".join(reasons),
            street=street,
            action_line=action_line,
            range_profile=range_profile,
            mark_type=mark.mark_type,
            status=mark.status,
            review_count=mark.review_count or 0,
            due_now=_study_mark_due_now(mark),
            last_reviewed_at=mark.last_reviewed_at,
            detail=detail,
        ),
        reason_codes,
    )


def _resolve_progress_period(payload: StudyProgressRequest) -> tuple:
    today = datetime.utcnow().date()
    if payload.period == "today":
        return today, today, "today"
    if payload.period == "7d":
        return today - timedelta(days=6), today, "last 7 days"
    if payload.period == "30d":
        return today - timedelta(days=29), today, "last 30 days"
    if payload.period == "custom":
        return payload.date_from, payload.date_to, "custom"
    return None, None, "all"


def _build_study_progress_response(db: Session, marks, events, period_label: str) -> StudyProgressResponse:
    mark_type_distribution: dict[str, int] = {}
    status_distribution: dict[str, int] = {}
    street_distribution: dict[str, int] = {}
    position_family_distribution: dict[str, int] = {}
    action_line_distribution: dict[str, int] = {}
    range_profile_distribution: dict[str, int] = {}
    board_tag_distribution: dict[str, int] = {}
    hero_tag_distribution: dict[str, int] = {}
    daily_review_counts: dict[str, int] = {}
    leak_groups: dict[str, dict[str, object]] = {}
    top_due_marks = []

    for mark in marks:
        mark_type_distribution[mark.mark_type] = mark_type_distribution.get(mark.mark_type, 0) + 1
        status_distribution[mark.status] = status_distribution.get(mark.status, 0) + 1
        if mark.last_reviewed_at and not events:
            key = mark.last_reviewed_at.date().isoformat()
            daily_review_counts[key] = daily_review_counts.get(key, 0) + 1
        if _study_mark_due_now(mark):
            top_due_marks.append(mark)
        try:
            detail = _detail_for_study_mark(db, mark)
        except HTTPException:
            continue
        street_distribution[detail.spot.street] = street_distribution.get(detail.spot.street, 0) + 1
        position_family_distribution[detail.spot.position_family] = position_family_distribution.get(detail.spot.position_family, 0) + 1
        tags = detail.pack_context.tags if detail.pack_context else {}
        for tag in tags.get("action_line", []):
            action_line_distribution[tag] = action_line_distribution.get(tag, 0) + 1
        range_profile = tags.get("range_profile")
        if range_profile:
            range_profile_distribution[range_profile] = range_profile_distribution.get(range_profile, 0) + 1
        for tag in tags.get("board", []):
            board_tag_distribution[tag] = board_tag_distribution.get(tag, 0) + 1
        for tag in tags.get("hero", []):
            hero_tag_distribution[tag] = hero_tag_distribution.get(tag, 0) + 1
        action_line = str((tags.get("action_line") or ["unknown"])[0]) if isinstance(tags.get("action_line"), list) else "unknown"
        range_profile = str(tags.get("range_profile") or "unknown")
        leak_key = f"{detail.spot.street}|{action_line}|{range_profile}"
        group = leak_groups.setdefault(
            leak_key,
            {
                "key": leak_key,
                "label": f"{detail.spot.street} / {action_line} / {range_profile}",
                "street": detail.spot.street,
                "action_line": action_line,
                "range_profile": range_profile,
                "marks": [],
            },
        )
        group["marks"].append(mark)

    top_due_items = [
        ReviewQueueItem(mark=StudyMarkRead.model_validate(mark), detail=_detail_for_study_mark(db, mark), due_now=True)
        for mark in sorted(top_due_marks, key=_review_queue_sort_key)[:5]
    ]
    total_review_count = sum(mark.review_count or 0 for mark in marks)
    event_counts: dict[str, int] = {}
    for event in events:
        event_counts[event.action] = event_counts.get(event.action, 0) + 1
        if event.action in {"done", "again", "later"}:
            day_key = event.created_at.date().isoformat()
            daily_review_counts[day_key] = daily_review_counts.get(day_key, 0) + 1
    reviewed_in_period = event_counts.get("done", 0) + event_counts.get("again", 0) + event_counts.get("later", 0)
    hard_mistake_total = mark_type_distribution.get("hard", 0) + mark_type_distribution.get("mistake", 0)
    leak_breakdown = _build_leak_breakdown(leak_groups)
    return StudyProgressResponse(
        period_label=period_label,
        total_marks=len(marks),
        open_count=status_distribution.get("open", 0),
        due_count=len(top_due_marks),
        done_count=status_distribution.get("done", 0),
        snoozed_count=status_distribution.get("snoozed", 0),
        archived_count=status_distribution.get("archived", 0),
        reviewed_count=len([mark for mark in marks if mark.last_reviewed_at is not None]),
        average_review_count=round(total_review_count / len(marks), 4) if marks else 0.0,
        reviewed_in_period=reviewed_in_period,
        again_count=event_counts.get("again", 0),
        later_count=event_counts.get("later", 0),
        done_action_count=event_counts.get("done", 0),
        archive_action_count=event_counts.get("archive", 0),
        again_rate=round(event_counts.get("again", 0) / max(reviewed_in_period, 1), 4),
        hard_mistake_share=round(hard_mistake_total / max(len(marks), 1), 4),
        due_open_ratio=round(len(top_due_marks) / max(status_distribution.get("open", 0), 1), 4),
        mark_type_distribution=mark_type_distribution,
        status_distribution=status_distribution,
        street_distribution=street_distribution,
        position_family_distribution=position_family_distribution,
        action_line_distribution=action_line_distribution,
        range_profile_distribution=range_profile_distribution,
        board_tag_distribution=board_tag_distribution,
        hero_tag_distribution=hero_tag_distribution,
        daily_review_counts=daily_review_counts,
        leak_breakdown=leak_breakdown,
        top_due_items=top_due_items,
    )


def _build_leak_breakdown(leak_groups: dict[str, dict[str, object]]) -> List[LeakBreakdownItem]:
    items: list[LeakBreakdownItem] = []
    for group in leak_groups.values():
        group_marks = group["marks"]
        review_total = sum(mark.review_count or 0 for mark in group_marks)
        items.append(
            LeakBreakdownItem(
                key=group["key"],
                label=group["label"],
                street=group["street"],
                action_line=group["action_line"],
                range_profile=group["range_profile"],
                total_marks=len(group_marks),
                open_count=len([mark for mark in group_marks if mark.status == "open"]),
                due_count=len([mark for mark in group_marks if _study_mark_due_now(mark)]),
                mistake_count=len([mark for mark in group_marks if mark.mark_type == "mistake"]),
                hard_count=len([mark for mark in group_marks if mark.mark_type == "hard"]),
                reviewed_count=len([mark for mark in group_marks if mark.last_reviewed_at is not None]),
                average_review_count=round(review_total / len(group_marks), 4) if group_marks else 0.0,
            )
        )
    return sorted(items, key=lambda item: (-item.mistake_count, -item.hard_count, -item.due_count, -item.total_marks))[:10]


@app.post("/batch-solve", response_model=BatchSolveRead)
def create_batch_solve(payload: BatchSolveCreate, db: Session = Depends(get_db)) -> BatchSolveRead:
    try:
        batch = create_batch_solve_job(db, payload.name, payload.spot_ids, payload.config_id, payload.skip_existing)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BatchSolveRead.model_validate(batch)


@app.get("/batch-solve", response_model=List[BatchSolveRead])
def read_batch_solve_jobs(db: Session = Depends(get_db)) -> List[BatchSolveRead]:
    return [BatchSolveRead.model_validate(row) for row in list_batch_solve_jobs(db)]


@app.get("/batch-solve/{batch_id}", response_model=BatchSolveSummary)
def read_batch_solve(batch_id: int, db: Session = Depends(get_db)) -> BatchSolveSummary:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return BatchSolveSummary(
        batch=BatchSolveRead.model_validate(batch),
        items=[BatchSolveItemRead.model_validate(item) for item in list_batch_solve_items(db, batch_id)],
    )


@app.get("/batch-solve/{batch_id}/items", response_model=List[BatchSolveItemRead])
def read_batch_solve_items(batch_id: int, db: Session = Depends(get_db)) -> List[BatchSolveItemRead]:
    if get_batch_solve_job(db, batch_id) is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return [BatchSolveItemRead.model_validate(item) for item in list_batch_solve_items(db, batch_id)]


@app.post("/batch-solve/{batch_id}/run", response_model=BatchSolveRead)
def run_batch_solve_endpoint(
    batch_id: int,
    payload: BatchSolveRunRequest = BatchSolveRunRequest(),
    db: Session = Depends(get_db),
) -> BatchSolveRead:
    try:
        batch = run_batch_solve(db, batch_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return BatchSolveRead.model_validate(batch)


@app.post("/batch-solve/{batch_id}/pause", response_model=BatchSolveRead)
def pause_batch_solve(batch_id: int, db: Session = Depends(get_db)) -> BatchSolveRead:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return BatchSolveRead.model_validate(mark_batch_paused(db, batch))


@app.post("/batch-solve/{batch_id}/resume", response_model=BatchSolveRead)
def resume_batch_solve(batch_id: int, db: Session = Depends(get_db)) -> BatchSolveRead:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return BatchSolveRead.model_validate(mark_batch_resumed(db, batch))


@app.post("/batch-solve/{batch_id}/cancel", response_model=BatchSolveRead)
def cancel_batch_solve(batch_id: int, db: Session = Depends(get_db)) -> BatchSolveRead:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return BatchSolveRead.model_validate(mark_batch_cancelled(db, batch))


@app.post("/batch-solve/{batch_id}/retry-failed", response_model=BatchSolveRead)
def retry_failed_batch_solve(batch_id: int, db: Session = Depends(get_db)) -> BatchSolveRead:
    batch = get_batch_solve_job(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return BatchSolveRead.model_validate(retry_failed_batch_items(db, batch))


@app.post("/solve-jobs", response_model=SolveJobRead)
def create_job(
    payload: SolveJobCreate,
    db: Session = Depends(get_db),
) -> SolveJobRead:
    return _solve_job_read(create_solve_job(db, payload.situation, payload.solver_name, payload.settings))


@app.get("/solve-jobs", response_model=List[SolveJobRead])
def list_jobs(db: Session = Depends(get_db)) -> List[SolveJobRead]:
    return [_solve_job_read(job) for job in list_solve_jobs(db)]


@app.get("/solve-jobs/{job_id}", response_model=SolveJobRead)
def read_job(job_id: int, db: Session = Depends(get_db)) -> SolveJobRead:
    job = get_solve_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Solve job not found")
    return _solve_job_read(job)


@app.post("/solve-jobs/{job_id}/run", response_model=SolveJobRead)
def run_job(job_id: int, db: Session = Depends(get_db)) -> SolveJobRead:
    job = get_solve_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Solve job not found")

    situation = PokerSituation.model_validate_json(job.situation_json)
    settings = SolverSettings.model_validate_json(job.settings_json) if job.settings_json else SolverSettings()
    mark_job_running(db, job)
    try:
        analysis = attach_quality_metadata(selected_solver_adapter().solve(situation, settings), situation)
        save_analysis_to_cache(db, situation, analysis, settings)
        return _solve_job_read(mark_job_done(db, job))
    except SolverExecutionError as exc:
        failed = mark_job_failed(db, job, str(exc))
        return _solve_job_read(failed)


def _solve_job_read(job) -> SolveJobRead:
    settings = SolverSettings.model_validate_json(job.settings_json) if getattr(job, "settings_json", None) else None
    return SolveJobRead.model_validate(job).model_copy(update={"settings": settings})
