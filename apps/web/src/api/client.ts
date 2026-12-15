import type {
  DecisionAnalysis,
  DecisionAdvisorHistoryResponse,
  DecisionAdvisorRequest,
  DecisionAdvisorResponse,
  DecisionResponse,
  CaptureConfig,
  CaptureConfigResponse,
  CardRecognitionRequest,
  CardRecognitionResponse,
  CardTemplateListResponse,
  CardTemplateSaveRequest,
  CardTemplateSaveResponse,
  CaptureRegionTestRequest,
  CaptureRegionTestResponse,
  CaptureScreenshotListResponse,
  CaptureSessionListResponse,
  CaptureSessionRead,
  CaptureSessionStartRequest,
  CaptureSessionTickResult,
  CaptureTickDetailResponse,
  CaptureTickReplayCorrectionResponse,
  CaptureFeedbackTaskCreateRequest,
  CaptureFeedbackTaskListResponse,
  CaptureFeedbackTaskRead,
  CaptureRegressionBatchRunResponse,
  CaptureRegressionCaseCreateRequest,
  CaptureRegressionCaseListResponse,
  CaptureRegressionCaseRead,
  CaptureRegressionCaseRunResponse,
  CaptureRegressionFailuresResponse,
  CaptureRegressionExportRequest,
  CaptureRegressionExportResponse,
  CaptureRegressionInventoryResponse,
  CaptureRegressionQualityGateResponse,
  CaptureTickHistoryResponse,
  CaptureTickReviewRequest,
  CaptureTickReviewResponse,
  DrillAnswerRequest,
  DrillAnswerResponse,
  DrillRecommendationRequest,
  DrillRecommendationResponse,
  DrillSessionCreateRequest,
  DrillSessionResponse,
  BatchSolveRead,
  BatchSolveSummary,
  LegalActionsResponse,
  KnowledgeBaseCandidatePlanQueueRequest,
  KnowledgeBaseCandidatePlanQueueAuditRequest,
  KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse,
  KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse,
  KnowledgeBaseCandidatePlanQueueAuditResponse,
  KnowledgeBaseCandidatePlanQueueBulkActionRequest,
  KnowledgeBaseCandidatePlanQueueBulkActionResponse,
  KnowledgeBaseCandidatePlanQueueResponse,
  KnowledgeBaseBuildCreate,
  KnowledgeBaseActivationDecisionResponse,
  KnowledgeBaseBranchMatchPreviewResponse,
  KnowledgeBaseBranchCandidateCreateRequest,
  KnowledgeBaseBranchCandidateCreateResponse,
  KnowledgeBaseBranchCandidateListResponse,
  KnowledgeBaseBranchCandidateRead,
  KnowledgeBaseBranchCandidateUpdateRequest,
  KnowledgeBaseBranchCandidatePromotionPreviewRequest,
  KnowledgeBaseBranchCandidatePromotionPreviewResponse,
  KnowledgeBaseBranchCandidatePromotionPlanSaveRequest,
  KnowledgeBaseBranchCandidatePromoteRequest,
  KnowledgeBaseBranchCandidatePromotionResponse,
  KnowledgeBaseBranchCandidatePromotionPresetsResponse,
  KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse,
  KnowledgeBaseBranchCandidateBuildRunRequest,
  KnowledgeBaseBranchCandidateBuildStatusResponse,
  KnowledgeBaseBranchCandidateFailuresResponse,
  KnowledgeBaseBranchCandidateRetryFailedRequest,
  KnowledgeBaseBranchesResponse,
  KnowledgeBaseSpotRouteDecisionResponse,
  KnowledgeBaseSpotRouteActionRequest,
  KnowledgeBaseSpotRouteActionResponse,
  KnowledgeBaseBuildCompareResponse,
  KnowledgeBaseCoverageGapsResponse,
  KnowledgeBaseExpansionPreviewRequest,
  KnowledgeBaseExpansionPreviewResponse,
  KnowledgeBaseEventRead,
  KnowledgeBaseManualActionEventRequest,
  KnowledgeBaseManualActionEventResponse,
  KnowledgeBaseManualActionEventHistoryResponse,
  KnowledgeBaseInventoryResponse,
  KnowledgeBaseNextExpansionsResponse,
  KnowledgeBasePrimaryAuditResponse,
  KnowledgeBaseRollbackRequest,
  KnowledgeBaseReadinessResponse,
  KnowledgeBaseBuildSummary,
  KnowledgeBaseScopeRead,
  MvpBatchRunChunkRequest,
  MvpBatchRunChunkResponse,
  MvpBatchStatusResponse,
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
  MvpNotificationChannelConfigRead,
  MvpNotificationChannelConfigUpdateRequest,
  MvpCoverageResponse,
  MvpGateResponse,
  MvpMissingCoverageBatchRequest,
  MvpMissingCoverageBatchResponse,
  MvpReadinessResponse,
  MvpRecommendedConfigResponse,
  MvpRunUntilLimitRequest,
  MvpRunUntilLimitResponse,
  MvpRunEventListResponse,
  MvpRunJobCreateRequest,
  MvpRunJobListResponse,
  MvpRunProgressSnapshot,
  MvpRunRecoveryRequest,
  MvpRunRecoveryResponse,
  MvpRunJobStatusResponse,
  MvpSolveNextRequest,
  MvpSolveNextResponse,
  MvpWorkerAlertAssignRequest,
  MvpWorkerAlertEventListResponse,
  MvpWorkerAlertResponse,
  MvpWorkerAlertActionRequest,
  MvpWorkerAlertSnoozeRequest,
  MvpWorkerAlertStateRead,
  MvpWorkerStatusListResponse,
  PokerSituation,
  RangeProfileRead,
  RealAnswerRequest,
  RealAnswerResponse,
  ReviewActionRequest,
  ReviewQueueRequest,
  ReviewQueueResponse,
  StudyProgressRequest,
  StudyProgressResponse,
  SolutionDetailResponse,
  SolutionCompareRequest,
  SolutionCompareResponse,
  SolutionLibrarySearchRequest,
  SolutionLibrarySearchResponse,
  SolverSettings,
  SituationParseRequest,
  SituationParseResponse,
  SituationInboxHistoryResponse,
  SituationInboxRequest,
  SituationInboxResponse,
  SolutionRecordRead,
  SolverConfigRead,
  SpotPackGenerateRequest,
  SpotPackPreviewResponse,
  SpotPackRead,
  SpotPackSummary,
  SpotPackTemplateRead,
  ActionLineTemplateRead,
  SpotLibrarySaveResponse,
  StudyMarkCreate,
  StudyMarkRead,
  SolverCapability,
  SolverQualityResponse,
  SolverStatus,
  SolveJobRead,
  ValidationResponse,
} from "./types";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URL;

export class ApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function formatFastApiError(payload: unknown): string {
  if (!payload || typeof payload !== "object") {
    return "Неожиданная ошибка API.";
  }

  const detail = (payload as { detail?: unknown }).detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (!item || typeof item !== "object") return String(item);
        const record = item as { loc?: unknown[]; msg?: string };
        const location = Array.isArray(record.loc) ? record.loc.join(".") : "input";
        return `${location}: ${record.msg ?? "Некорректное значение"}`;
      })
      .join("\n");
  }

  if (typeof detail === "string") {
    return detail;
  }

  return "Запрос не выполнен.";
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...(options?.headers ?? {}),
      },
      ...options,
    });
  } catch {
    throw new ApiError(`Не удалось подключиться к API по адресу ${API_BASE_URL}.`);
  }

  let payload: unknown = null;
  const text = await response.text();
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      throw new ApiError("API вернул некорректный JSON.", response.status);
    }
  }

  if (!response.ok) {
    throw new ApiError(formatFastApiError(payload), response.status);
  }

  return payload as T;
}

export function getHealth(): Promise<{ status: string }> {
  return request("/health");
}

export function validateSituation(situation: PokerSituation): Promise<ValidationResponse> {
  return request("/validate-situation", {
    method: "POST",
    body: JSON.stringify(situation),
  });
}

export function getLegalActions(situation: PokerSituation): Promise<LegalActionsResponse> {
  return request("/legal-actions", {
    method: "POST",
    body: JSON.stringify(situation),
  });
}

export function analyzeDecision(situation: PokerSituation, settings?: SolverSettings): Promise<DecisionAnalysis> {
  if (settings) {
    return request("/solver/analyze", {
      method: "POST",
      body: JSON.stringify({ situation, settings }),
    });
  }
  return request("/analyze-decision", {
    method: "POST",
    body: JSON.stringify(situation),
  });
}

export function getRealAnswer(payload: RealAnswerRequest): Promise<RealAnswerResponse> {
  return request("/real-answer", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function recommendDecision(payload: DecisionAdvisorRequest): Promise<DecisionAdvisorResponse> {
  return request("/decision/recommend", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getDecisionAdvice(payload: DecisionAdvisorRequest): Promise<DecisionResponse> {
  return request("/decision/advice", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMvpGate(): Promise<MvpGateResponse> {
  return request("/mvp/gate");
}

export function getMvpReadiness(): Promise<MvpReadinessResponse> {
  return request("/mvp/readiness");
}

export function getMvpRecommendedConfig(): Promise<MvpRecommendedConfigResponse> {
  return request("/mvp/recommended-config");
}

export function getMvpCoverage(): Promise<MvpCoverageResponse> {
  return request("/mvp/coverage");
}

export function createMvpMissingBatch(payload: MvpMissingCoverageBatchRequest): Promise<MvpMissingCoverageBatchResponse> {
  return request("/mvp/coverage/create-missing-batch", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function solveNextMvpBatch(payload: MvpSolveNextRequest): Promise<MvpSolveNextResponse> {
  return request("/mvp/solve-next", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMvpBatchStatus(batchId: number): Promise<MvpBatchStatusResponse> {
  return request(`/mvp/batch/${batchId}/status`);
}

export function runMvpBatchChunk(batchId: number, payload: MvpBatchRunChunkRequest): Promise<MvpBatchRunChunkResponse> {
  return request(`/mvp/batch/${batchId}/run-chunk`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function runMvpBatchUntilLimit(batchId: number, payload: MvpRunUntilLimitRequest): Promise<MvpRunUntilLimitResponse> {
  return request(`/mvp/batch/${batchId}/run-until-limit`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createMvpRunJob(payload: MvpRunJobCreateRequest): Promise<MvpRunJobStatusResponse> {
  return request("/mvp/run-jobs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listMvpRunJobs(limit = 20): Promise<MvpRunJobListResponse> {
  return request(`/mvp/run-jobs?limit=${limit}`);
}

export function listMvpRunEvents(limit = 20, eventType?: string): Promise<MvpRunEventListResponse> {
  const query = new URLSearchParams({ limit: String(limit) });
  if (eventType) query.set("event_type", eventType);
  return request(`/mvp/run-events?${query.toString()}`);
}

export function listMvpRunJobEvents(runId: number, limit = 100): Promise<MvpRunEventListResponse> {
  return request(`/mvp/run-jobs/${runId}/events?limit=${limit}`);
}

export function getMvpRunJob(runId: number): Promise<MvpRunJobStatusResponse> {
  return request(`/mvp/run-jobs/${runId}`);
}

export function getMvpRunJobProgress(runId: number): Promise<MvpRunProgressSnapshot | null> {
  return request(`/mvp/run-jobs/${runId}/progress`);
}

export function executeMvpRunJob(runId: number): Promise<MvpRunJobStatusResponse> {
  return request(`/mvp/run-jobs/${runId}/execute`, { method: "POST" });
}

export function cancelMvpRunJob(runId: number): Promise<MvpRunJobStatusResponse> {
  return request(`/mvp/run-jobs/${runId}/cancel`, { method: "POST" });
}

export function recoverStuckMvpRunJobs(payload: MvpRunRecoveryRequest): Promise<MvpRunRecoveryResponse> {
  return request("/mvp/run-jobs/recover-stuck", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listMvpWorkers(limit = 20): Promise<MvpWorkerStatusListResponse> {
  return request(`/mvp/workers?limit=${limit}`);
}

export function getMvpWorkerAlerts(params: { staleWorkerSeconds?: number; stuckJobSeconds?: number; limit?: number; includeSnoozed?: boolean; assignedTo?: string; onlyUnassigned?: boolean } = {}): Promise<MvpWorkerAlertResponse> {
  const query = new URLSearchParams({
    stale_worker_seconds: String(params.staleWorkerSeconds ?? 120),
    stuck_job_seconds: String(params.stuckJobSeconds ?? 300),
    limit: String(params.limit ?? 50),
    include_snoozed: String(params.includeSnoozed ?? false),
  });
  if (params.assignedTo) query.set("assigned_to", params.assignedTo);
  if (params.onlyUnassigned) query.set("only_unassigned", "true");
  return request(`/mvp/workers/alerts?${query.toString()}`);
}

export function acknowledgeMvpWorkerAlert(alertId: string, payload: MvpWorkerAlertActionRequest): Promise<MvpWorkerAlertStateRead> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/acknowledge`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function snoozeMvpWorkerAlert(alertId: string, payload: MvpWorkerAlertSnoozeRequest): Promise<MvpWorkerAlertStateRead> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/snooze`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function unsnoozeMvpWorkerAlert(alertId: string, payload: MvpWorkerAlertActionRequest): Promise<MvpWorkerAlertStateRead> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/unsnooze`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function resolveMvpWorkerAlert(alertId: string, payload: MvpWorkerAlertActionRequest): Promise<MvpWorkerAlertStateRead> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/resolve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function assignMvpWorkerAlert(alertId: string, payload: MvpWorkerAlertAssignRequest): Promise<MvpWorkerAlertStateRead> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/assign`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function unassignMvpWorkerAlert(alertId: string, payload: MvpWorkerAlertActionRequest): Promise<MvpWorkerAlertStateRead> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/unassign`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listMvpWorkerAlertEvents(params: { limit?: number; alertId?: string; eventType?: string; actor?: string } = {}): Promise<MvpWorkerAlertEventListResponse> {
  const query = new URLSearchParams();
  query.set("limit", String(params.limit ?? 20));
  if (params.alertId) query.set("alert_id", params.alertId);
  if (params.eventType) query.set("event_type", params.eventType);
  if (params.actor) query.set("actor", params.actor);
  return request(`/mvp/workers/alert-events?${query.toString()}`);
}

export function listMvpWorkerAlertHistory(alertId: string, limit = 20): Promise<MvpWorkerAlertEventListResponse> {
  return request(`/mvp/workers/alerts/${encodeURIComponent(alertId)}/events?limit=${limit}`);
}

export function listMvpAlertNotifications(params: { limit?: number; status?: string; recipient?: string; channel?: string } = {}): Promise<MvpAlertNotificationListResponse> {
  const query = new URLSearchParams();
  query.set("limit", String(params.limit ?? 20));
  if (params.status) query.set("status", params.status);
  if (params.recipient) query.set("recipient", params.recipient);
  if (params.channel) query.set("channel", params.channel);
  return request(`/mvp/workers/notifications?${query.toString()}`);
}

export function buildMvpAlertNotifications(payload: MvpAlertNotificationBuildRequest): Promise<MvpAlertNotificationBuildResponse> {
  return request("/mvp/workers/notifications/build", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function markMvpAlertNotificationSent(notificationId: number): Promise<MvpAlertNotificationRead> {
  return request(`/mvp/workers/notifications/${notificationId}/mark-sent`, { method: "POST" });
}

export function markMvpAlertNotificationSkipped(notificationId: number): Promise<MvpAlertNotificationRead> {
  return request(`/mvp/workers/notifications/${notificationId}/mark-skipped`, { method: "POST" });
}

export function getMvpNotificationScheduler(schedulerId = "dashboard-scheduler"): Promise<MvpNotificationSchedulerStateRead> {
  return request(`/mvp/workers/notifications/scheduler?scheduler_id=${encodeURIComponent(schedulerId)}`);
}

export function runMvpNotificationSchedulerOnce(payload: MvpNotificationSchedulerRunRequest): Promise<MvpNotificationSchedulerRunResponse> {
  return request("/mvp/workers/notifications/scheduler/run-once", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function stopMvpNotificationScheduler(schedulerId = "dashboard-scheduler"): Promise<MvpNotificationSchedulerStateRead> {
  return request(`/mvp/workers/notifications/scheduler/stop?scheduler_id=${encodeURIComponent(schedulerId)}`, { method: "POST" });
}

export function deliverMvpAlertNotifications(payload: MvpNotificationDeliveryRequest): Promise<MvpNotificationDeliveryResponse> {
  return request("/mvp/workers/notifications/deliver", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deliverMvpAlertNotification(notificationId: number): Promise<MvpNotificationDeliveryResponse> {
  return request(`/mvp/workers/notifications/${notificationId}/deliver`, { method: "POST" });
}

export function retryMvpAlertNotifications(payload: MvpNotificationRetryRequest): Promise<MvpNotificationRetryResponse> {
  return request("/mvp/workers/notifications/retry-failed", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMvpNotificationChannelConfig(channel: string, recipient: string): Promise<MvpNotificationChannelConfigRead> {
  return request(`/mvp/workers/notifications/channel-configs/${encodeURIComponent(channel)}/${encodeURIComponent(recipient)}`);
}

export function updateMvpNotificationChannelConfig(channel: string, recipient: string, payload: MvpNotificationChannelConfigUpdateRequest): Promise<MvpNotificationChannelConfigRead> {
  return request(`/mvp/workers/notifications/channel-configs/${encodeURIComponent(channel)}/${encodeURIComponent(recipient)}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function listRecentDecisionAdvisorEvents(params: { limit?: number; actor?: string; status?: string; source?: string } = {}): Promise<DecisionAdvisorHistoryResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.actor) query.set("actor", params.actor);
  if (params.status) query.set("status", params.status);
  if (params.source) query.set("source", params.source);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/decision/recent${suffix}`);
}

export function parseDecisionSituation(payload: SituationParseRequest): Promise<SituationParseResponse> {
  return request("/decision/parse-situation", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function sendDecisionInboxItem(payload: SituationInboxRequest): Promise<SituationInboxResponse> {
  return request("/decision/inbox", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listDecisionInboxItems(params: { limit?: number; source?: string; status?: string } = {}): Promise<SituationInboxHistoryResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.source) query.set("source", params.source);
  if (params.status) query.set("status", params.status);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/decision/inbox${suffix}`);
}

export function getCaptureConfig(): Promise<CaptureConfigResponse> {
  return request("/capture/config");
}

export function saveCaptureConfig(payload: CaptureConfig): Promise<CaptureConfigResponse> {
  return request("/capture/config", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function listCaptureScreenshots(limit = 20): Promise<CaptureScreenshotListResponse> {
  return request(`/capture/screenshots?${new URLSearchParams({ limit: String(limit) }).toString()}`);
}

export function getCaptureScreenshotUrl(filename: string): string {
  return `${API_BASE_URL}/capture/screenshots/${encodeURIComponent(filename)}`;
}

export function testCaptureRegions(payload: CaptureRegionTestRequest): Promise<CaptureRegionTestResponse> {
  return request("/capture/test-regions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function recognizeCaptureCards(payload: CardRecognitionRequest): Promise<CardRecognitionResponse> {
  return request("/capture/recognize-cards", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listCardTemplates(): Promise<CardTemplateListResponse> {
  return request("/capture/card-templates");
}

export function saveCardTemplate(payload: CardTemplateSaveRequest): Promise<CardTemplateSaveResponse> {
  return request("/capture/card-templates", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getCardTemplateImageUrl(templateType: string, templateKey: string): string {
  return `${API_BASE_URL}/capture/card-templates/${encodeURIComponent(templateType)}/${encodeURIComponent(templateKey)}`;
}

export function startCaptureSession(payload: CaptureSessionStartRequest): Promise<CaptureSessionRead> {
  return request("/capture/sessions/start", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listCaptureSessions(): Promise<CaptureSessionListResponse> {
  return request("/capture/sessions");
}

export function getCaptureSession(sessionId: string): Promise<CaptureSessionRead> {
  return request(`/capture/sessions/${encodeURIComponent(sessionId)}`);
}

export function getCaptureSessionLastTick(sessionId: string): Promise<CaptureSessionTickResult | null> {
  return request(`/capture/sessions/${encodeURIComponent(sessionId)}/last-tick`);
}

export function runCaptureSessionTick(sessionId: string): Promise<CaptureSessionTickResult> {
  return request(`/capture/sessions/${encodeURIComponent(sessionId)}/tick`, {
    method: "POST",
  });
}

export function listCaptureTicks(params: { limit?: number; decision_status?: string; needs_review?: boolean; has_warnings?: boolean; session_id?: string } = {}): Promise<CaptureTickHistoryResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.decision_status) query.set("decision_status", params.decision_status);
  if (typeof params.needs_review === "boolean") query.set("needs_review", String(params.needs_review));
  if (typeof params.has_warnings === "boolean") query.set("has_warnings", String(params.has_warnings));
  if (params.session_id) query.set("session_id", params.session_id);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/capture/ticks${suffix}`);
}

export function getCaptureTick(sourceRef: string): Promise<CaptureTickDetailResponse> {
  return request(`/capture/ticks/${encodeURIComponent(sourceRef)}`);
}

export function reviewCaptureTick(sourceRef: string, payload: CaptureTickReviewRequest): Promise<CaptureTickReviewResponse> {
  return request(`/capture/ticks/${encodeURIComponent(sourceRef)}/review`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function replayCaptureTickCorrection(sourceRef: string): Promise<CaptureTickReplayCorrectionResponse> {
  return request(`/capture/ticks/${encodeURIComponent(sourceRef)}/replay-correction`, {
    method: "POST",
  });
}

export function createCaptureFeedbackTask(sourceRef: string, payload: CaptureFeedbackTaskCreateRequest): Promise<CaptureFeedbackTaskRead> {
  return request(`/capture/ticks/${encodeURIComponent(sourceRef)}/feedback-task`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listCaptureFeedbackTasks(params: { limit?: number; status?: string; task_type?: string; source_ref?: string } = {}): Promise<CaptureFeedbackTaskListResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.status) query.set("status", params.status);
  if (params.task_type) query.set("task_type", params.task_type);
  if (params.source_ref) query.set("source_ref", params.source_ref);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/capture/feedback-tasks${suffix}`);
}

export function updateCaptureFeedbackTaskStatus(taskId: number, payload: { status: "open" | "in_progress" | "done" | "ignored"; notes?: string | null; actor?: string | null }): Promise<CaptureFeedbackTaskRead> {
  return request(`/capture/feedback-tasks/${taskId}/status`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createCaptureRegressionCase(sourceRef: string, payload: CaptureRegressionCaseCreateRequest): Promise<CaptureRegressionCaseRead> {
  return request(`/capture/ticks/${encodeURIComponent(sourceRef)}/regression-case`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listCaptureRegressionCases(params: { limit?: number; case_type?: string; quality_label?: string; source_ref?: string; tag?: string } = {}): Promise<CaptureRegressionCaseListResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.case_type) query.set("case_type", params.case_type);
  if (params.quality_label) query.set("quality_label", params.quality_label);
  if (params.source_ref) query.set("source_ref", params.source_ref);
  if (params.tag) query.set("tag", params.tag);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/capture/regression-cases${suffix}`);
}

export function runCaptureRegressionCase(caseId: string): Promise<CaptureRegressionCaseRunResponse> {
  return request(`/capture/regression-cases/${encodeURIComponent(caseId)}/run`, { method: "POST" });
}

export function runCaptureRegressionCases(params: { case_type?: string; quality_label?: string; tag?: string; limit?: number } = {}): Promise<CaptureRegressionBatchRunResponse> {
  return request("/capture/regression-cases/run", {
    method: "POST",
    body: JSON.stringify({ limit: 50, ...params }),
  });
}

export function getCaptureRegressionInventory(): Promise<CaptureRegressionInventoryResponse> {
  return request("/capture/regression-inventory");
}

export function getCaptureRegressionQualityGate(): Promise<CaptureRegressionQualityGateResponse> {
  return request("/capture/regression-quality-gate");
}

export function listCaptureRegressionFailures(limit = 50): Promise<CaptureRegressionFailuresResponse> {
  return request(`/capture/regression-failures?${new URLSearchParams({ limit: String(limit) }).toString()}`);
}

export function exportCaptureRegressionCases(payload: CaptureRegressionExportRequest): Promise<CaptureRegressionExportResponse> {
  return request("/capture/regression-cases/export", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function stopCaptureSession(sessionId: string): Promise<CaptureSessionRead> {
  return request(`/capture/sessions/${encodeURIComponent(sessionId)}/stop`, {
    method: "POST",
  });
}

export function previewKnowledgeBaseBranchMatch(payload: RealAnswerRequest): Promise<KnowledgeBaseBranchMatchPreviewResponse> {
  return request("/knowledge-base/branch-match-preview", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function decideKnowledgeBaseSpotRoute(payload: RealAnswerRequest): Promise<KnowledgeBaseSpotRouteDecisionResponse> {
  return request("/knowledge-base/spot-route-decision", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function runKnowledgeBaseSpotRouteAction(payload: KnowledgeBaseSpotRouteActionRequest): Promise<KnowledgeBaseSpotRouteActionResponse> {
  return request("/knowledge-base/spot-route-action", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createKnowledgeBaseBranchCandidate(payload: KnowledgeBaseBranchCandidateCreateRequest): Promise<KnowledgeBaseBranchCandidateCreateResponse> {
  return request("/knowledge-base/branch-candidates", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getKnowledgeBaseBranchCandidates(): Promise<KnowledgeBaseBranchCandidateListResponse> {
  return request("/knowledge-base/branch-candidates");
}

export function getKnowledgeBaseBranchCandidate(candidateId: string): Promise<KnowledgeBaseBranchCandidateRead> {
  return request(`/knowledge-base/branch-candidates/${encodeURIComponent(candidateId)}`);
}

export function updateKnowledgeBaseBranchCandidate(candidateId: string, payload: KnowledgeBaseBranchCandidateUpdateRequest): Promise<KnowledgeBaseBranchCandidateRead> {
  return request(`/knowledge-base/branch-candidates/${encodeURIComponent(candidateId)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function loadKnowledgeBaseBranchCandidatePlanQueue(payload: KnowledgeBaseCandidatePlanQueueRequest): Promise<KnowledgeBaseCandidatePlanQueueResponse> {
  return request("/knowledge-base/branch-candidate-plan-queue", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function auditKnowledgeBaseBranchCandidatePlanQueue(payload: KnowledgeBaseCandidatePlanQueueAuditRequest): Promise<KnowledgeBaseCandidatePlanQueueAuditResponse> {
  return request("/knowledge-base/branch-candidate-plan-queue/audit", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listKnowledgeBaseBranchCandidatePlanQueueAuditApprovals(params: { limit?: number; status?: string; intended_action?: string; active_only?: boolean } = {}): Promise<KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.status) query.set("status", params.status);
  if (params.intended_action) query.set("intended_action", params.intended_action);
  if (params.active_only !== undefined) query.set("active_only", String(params.active_only));
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/knowledge-base/branch-candidate-plan-queue/audit-approvals${suffix}`);
}

export function getKnowledgeBaseBranchCandidatePlanQueueAuditApprovalDetail(token: string): Promise<KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse> {
  return request(`/knowledge-base/branch-candidate-plan-queue/audit-approvals/${encodeURIComponent(token)}`);
}

export function runKnowledgeBaseBranchCandidatePlanQueueBulkAction(payload: KnowledgeBaseCandidatePlanQueueBulkActionRequest): Promise<KnowledgeBaseCandidatePlanQueueBulkActionResponse> {
  return request("/knowledge-base/branch-candidate-plan-queue/bulk-action", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getKnowledgeBaseBranchCandidatePromotionPresets(): Promise<KnowledgeBaseBranchCandidatePromotionPresetsResponse> {
  return request("/knowledge-base/branch-candidate-promotion-presets");
}

export function previewKnowledgeBaseBranchCandidatePromotion(candidateId: string, payload: KnowledgeBaseBranchCandidatePromotionPreviewRequest): Promise<KnowledgeBaseBranchCandidatePromotionPreviewResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/promotion-preview`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getKnowledgeBaseBranchCandidatePromotionPresetRecommendation(candidateId: string, configId: string): Promise<KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/promotion-preset-recommendation?config_id=${encodeURIComponent(configId)}`);
}

export function saveKnowledgeBaseBranchCandidatePromotionPlan(candidateId: string, payload: KnowledgeBaseBranchCandidatePromotionPlanSaveRequest): Promise<KnowledgeBaseBranchCandidateRead> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/promotion-plan`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function promoteKnowledgeBaseBranchCandidate(candidateId: string, payload: KnowledgeBaseBranchCandidatePromoteRequest): Promise<KnowledgeBaseBranchCandidatePromotionResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/promote`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getKnowledgeBaseBranchCandidateBuildStatus(candidateId: string): Promise<KnowledgeBaseBranchCandidateBuildStatusResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/build-status`);
}

export function runKnowledgeBaseBranchCandidateBuild(candidateId: string, payload: KnowledgeBaseBranchCandidateBuildRunRequest): Promise<KnowledgeBaseBranchCandidateBuildStatusResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/build-run`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getKnowledgeBaseBranchCandidateActivationDecision(candidateId: string): Promise<KnowledgeBaseBranchCandidateBuildStatusResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/activation-decision`);
}

export function getKnowledgeBaseBranchCandidateFailures(candidateId: string): Promise<KnowledgeBaseBranchCandidateFailuresResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/failures`);
}

export function retryKnowledgeBaseBranchCandidateFailures(candidateId: string, payload: KnowledgeBaseBranchCandidateRetryFailedRequest): Promise<KnowledgeBaseBranchCandidateBuildStatusResponse> {
  return request(`/knowledge-base/branch-candidates/${candidateId}/retry-failed`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createSolveJob(situation: PokerSituation, solverName = "mock_solver", settings?: SolverSettings): Promise<SolveJobRead> {
  return request("/solve-jobs", {
    method: "POST",
    body: JSON.stringify({ situation, solver_name: solverName, settings }),
  });
}

export function getSolveJob(id: number): Promise<SolveJobRead> {
  return request(`/solve-jobs/${id}`);
}

export function listSolveJobs(): Promise<SolveJobRead[]> {
  return request("/solve-jobs");
}

export function checkSolverCapability(situation: PokerSituation, settings?: SolverSettings): Promise<SolverCapability> {
  return request("/solver/capability", {
    method: "POST",
    body: JSON.stringify(settings ? { situation, settings } : situation),
  });
}

export function runSolveJob(id: number): Promise<SolveJobRead> {
  return request(`/solve-jobs/${id}/run`, {
    method: "POST",
  });
}

export function getSolverStatus(): Promise<SolverStatus> {
  return request("/solver/status");
}

export function debugSolverQuality(situation: PokerSituation): Promise<SolverQualityResponse> {
  return request("/solver/debug/quality-check", {
    method: "POST",
    body: JSON.stringify(situation),
  });
}

export function saveCurrentToSpotLibrary(
  situation: PokerSituation,
  settings: SolverSettings,
  analysis: DecisionAnalysis,
): Promise<SpotLibrarySaveResponse> {
  return request("/spot-library/save-current", {
    method: "POST",
    body: JSON.stringify({ situation, settings, analysis, config_name: "manual" }),
  });
}

export function listSpotLibrarySolutions(): Promise<SolutionRecordRead[]> {
  return request("/spot-library/solutions");
}

export function listSpotLibraryConfigs(): Promise<SolverConfigRead[]> {
  return request("/spot-library/configs");
}

export function searchSolutionLibrary(payload: SolutionLibrarySearchRequest): Promise<SolutionLibrarySearchResponse> {
  return request("/spot-library/search", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getSolutionDetail(solutionId: string): Promise<SolutionDetailResponse> {
  return request(`/spot-library/solutions/${encodeURIComponent(solutionId)}/detail`);
}

export function getSpotSolutionDetail(spotId: string, configId: string): Promise<SolutionDetailResponse> {
  return request(`/spot-library/spots/${encodeURIComponent(spotId)}/detail?config_id=${encodeURIComponent(configId)}`);
}

export function compareSolutions(payload: SolutionCompareRequest): Promise<SolutionCompareResponse> {
  return request("/spot-library/compare", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createStudyMark(payload: StudyMarkCreate): Promise<StudyMarkRead> {
  return request("/study-marks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listStudyMarks(params: { markType?: string; spotId?: string; configId?: string } = {}): Promise<StudyMarkRead[]> {
  const search = new URLSearchParams();
  if (params.markType) search.set("mark_type", params.markType);
  if (params.spotId) search.set("spot_id", params.spotId);
  if (params.configId) search.set("config_id", params.configId);
  const query = search.toString();
  return request(`/study-marks${query ? `?${query}` : ""}`);
}

export function deleteStudyMark(markId: number): Promise<{ deleted: boolean }> {
  return request(`/study-marks/${markId}`, { method: "DELETE" });
}

export function loadReviewQueue(payload: ReviewQueueRequest): Promise<ReviewQueueResponse> {
  return request("/study-review/queue", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function applyReviewAction(markId: number, action: ReviewActionRequest["action"]): Promise<StudyMarkRead> {
  return request(`/study-review/${markId}/action`, {
    method: "POST",
    body: JSON.stringify({ action }),
  });
}

export function loadStudyProgress(payload: StudyProgressRequest): Promise<StudyProgressResponse> {
  return request("/study-review/progress", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loadDrillRecommendations(payload: DrillRecommendationRequest): Promise<DrillRecommendationResponse> {
  return request("/study-review/drills/recommendations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createDrillSession(payload: DrillSessionCreateRequest): Promise<DrillSessionResponse> {
  return request("/study-review/drills/sessions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getDrillSession(sessionId: string): Promise<DrillSessionResponse> {
  return request(`/study-review/drills/sessions/${sessionId}`);
}

export function answerDrillItem(sessionId: string, itemId: number, payload: DrillAnswerRequest): Promise<DrillAnswerResponse> {
  return request(`/study-review/drills/sessions/${sessionId}/items/${itemId}/answer`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function skipDrillItem(sessionId: string, itemId: number): Promise<DrillSessionResponse> {
  return request(`/study-review/drills/sessions/${sessionId}/items/${itemId}/skip`, {
    method: "POST",
  });
}

export function generateSpotPack(payload: SpotPackGenerateRequest): Promise<SpotPackSummary> {
  return request("/spot-packs/generate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function previewSpotPack(payload: SpotPackGenerateRequest): Promise<SpotPackPreviewResponse> {
  return request("/spot-packs/preview", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listSpotPackTemplates(): Promise<SpotPackTemplateRead[]> {
  return request("/spot-packs/templates");
}

export function listActionLineTemplates(params: { street?: string; positionFamily?: string } = {}): Promise<ActionLineTemplateRead[]> {
  const search = new URLSearchParams();
  if (params.street) search.set("street", params.street);
  if (params.positionFamily) search.set("position_family", params.positionFamily);
  const query = search.toString();
  return request(`/spot-packs/action-line-templates${query ? `?${query}` : ""}`);
}

export function listRangeProfiles(params: { street?: string; positionFamily?: string; actionLineTag?: string } = {}): Promise<RangeProfileRead[]> {
  const search = new URLSearchParams();
  if (params.street) search.set("street", params.street);
  if (params.positionFamily) search.set("position_family", params.positionFamily);
  if (params.actionLineTag) search.set("action_line_tag", params.actionLineTag);
  const query = search.toString();
  return request(`/spot-packs/range-profiles${query ? `?${query}` : ""}`);
}

export function generateSpotPackFromTemplate(templateId: string, configId: string, name?: string): Promise<SpotPackSummary> {
  return request("/spot-packs/generate-from-template", {
    method: "POST",
    body: JSON.stringify({ template_id: templateId, config_id: configId, name }),
  });
}

export function listSpotPacks(): Promise<SpotPackRead[]> {
  return request("/spot-packs");
}

export function createBatchFromSpotPack(
  packId: string,
  configId?: string,
  includeBoardTags: string[] = [],
  includeHeroTags: string[] = [],
  includeRunoutTags: string[] = [],
  includeActionLineTags: string[] = [],
  includeRangeProfileIds: string[] = [],
  street?: "flop" | "turn" | "river",
  nodePath?: string,
): Promise<BatchSolveRead> {
  return request(`/spot-packs/${packId}/create-batch`, {
    method: "POST",
    body: JSON.stringify({
      config_id: configId,
      skip_existing: true,
      include_board_tags: includeBoardTags,
      include_hero_tags: includeHeroTags,
      include_runout_tags: includeRunoutTags,
      include_action_line_tags: includeActionLineTags,
      include_range_profile_ids: includeRangeProfileIds,
      street,
      node_path: nodePath,
    }),
  });
}

export function listSpotPackItems(
  packId: string,
  params: { limit?: number; offset?: number; boardTag?: string; heroTag?: string; runoutTag?: string; rangeProfileId?: string; street?: string } = {},
): Promise<import("./types").SpotPackItemRead[]> {
  const search = new URLSearchParams();
  if (params.limit) search.set("limit", String(params.limit));
  if (params.offset) search.set("offset", String(params.offset));
  if (params.boardTag) search.set("board_tag", params.boardTag);
  if (params.heroTag) search.set("hero_tag", params.heroTag);
  if (params.runoutTag) search.set("runout_tag", params.runoutTag);
  if (params.rangeProfileId) search.set("range_profile_id", params.rangeProfileId);
  if (params.street) search.set("street", params.street);
  const query = search.toString();
  return request(`/spot-packs/${packId}/items${query ? `?${query}` : ""}`);
}

export function listBatchSolves(): Promise<BatchSolveRead[]> {
  return request("/batch-solve");
}

export function createBatchSolve(name: string, spotIds: string[], configId: string): Promise<BatchSolveRead> {
  return request("/batch-solve", {
    method: "POST",
    body: JSON.stringify({ name, spot_ids: spotIds, config_id: configId, skip_existing: true }),
  });
}

export function runBatchSolve(batchId: number, maxItems = 5): Promise<BatchSolveRead> {
  return request(`/batch-solve/${batchId}/run`, {
    method: "POST",
    body: JSON.stringify({ max_items: maxItems, retry_failed: false, stop_on_error: false }),
  });
}

export function getBatchSolve(batchId: number): Promise<BatchSolveSummary> {
  return request(`/batch-solve/${batchId}`);
}

export function pauseBatchSolve(batchId: number): Promise<BatchSolveRead> {
  return request(`/batch-solve/${batchId}/pause`, { method: "POST" });
}

export function resumeBatchSolve(batchId: number): Promise<BatchSolveRead> {
  return request(`/batch-solve/${batchId}/resume`, { method: "POST" });
}

export function cancelBatchSolve(batchId: number): Promise<BatchSolveRead> {
  return request(`/batch-solve/${batchId}/cancel`, { method: "POST" });
}

export function retryFailedBatchSolve(batchId: number): Promise<BatchSolveRead> {
  return request(`/batch-solve/${batchId}/retry-failed`, { method: "POST" });
}

export function listKnowledgeBaseScopes(): Promise<KnowledgeBaseScopeRead[]> {
  return request("/knowledge-base/scopes");
}

export function listKnowledgeBaseBuilds(): Promise<KnowledgeBaseBuildSummary[]> {
  return request("/knowledge-base/builds");
}

export function getKnowledgeBaseBuild(buildId: string): Promise<KnowledgeBaseBuildSummary> {
  return request(`/knowledge-base/builds/${encodeURIComponent(buildId)}`);
}

export function getKnowledgeBaseInventory(): Promise<KnowledgeBaseInventoryResponse> {
  return request("/knowledge-base/inventory");
}

export function getKnowledgeBasePrimaryAudit(): Promise<KnowledgeBasePrimaryAuditResponse> {
  return request("/knowledge-base/primary-audit");
}

export function listKnowledgeBaseEvents(limit = 20): Promise<KnowledgeBaseEventRead[]> {
  const params = new URLSearchParams({ limit: String(limit) });
  return request(`/knowledge-base/events?${params.toString()}`);
}

export function recordKnowledgeBaseManualActionEvent(payload: KnowledgeBaseManualActionEventRequest): Promise<KnowledgeBaseManualActionEventResponse> {
  return request("/knowledge-base/manual-action-events", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listKnowledgeBaseManualActionEvents(params: {
  limit?: number;
  actor?: string;
  action?: "candidate_promote" | "candidate_build_run" | "build_run" | "";
  from_approval?: string;
  candidate_id?: string;
  build_id?: string;
} = {}): Promise<KnowledgeBaseManualActionEventHistoryResponse> {
  const query = new URLSearchParams();
  if (params.limit) query.set("limit", String(params.limit));
  if (params.actor) query.set("actor", params.actor);
  if (params.action) query.set("action", params.action);
  if (params.from_approval) query.set("from_approval", params.from_approval);
  if (params.candidate_id) query.set("candidate_id", params.candidate_id);
  if (params.build_id) query.set("build_id", params.build_id);
  const suffix = query.toString() ? `?${query.toString()}` : "";
  return request(`/knowledge-base/manual-action-events${suffix}`);
}

export function getKnowledgeBaseCoverageGaps(): Promise<KnowledgeBaseCoverageGapsResponse> {
  return request("/knowledge-base/coverage-gaps");
}

export function getKnowledgeBaseNextExpansions(configId?: string): Promise<KnowledgeBaseNextExpansionsResponse> {
  const suffix = configId ? `?${new URLSearchParams({ config_id: configId }).toString()}` : "";
  return request(`/knowledge-base/next-expansions${suffix}`);
}

export function getKnowledgeBaseBranches(): Promise<KnowledgeBaseBranchesResponse> {
  return request("/knowledge-base/branches");
}

export function compareKnowledgeBaseBuild(buildId: string, otherBuildId: string): Promise<KnowledgeBaseBuildCompareResponse> {
  const params = new URLSearchParams({ other_build_id: otherBuildId });
  return request(`/knowledge-base/builds/${buildId}/compare?${params.toString()}`);
}

export function getKnowledgeBaseActivationDecision(buildId: string): Promise<KnowledgeBaseActivationDecisionResponse> {
  return request(`/knowledge-base/builds/${buildId}/activation-decision`);
}

export function previewKnowledgeBaseExpansion(payload: KnowledgeBaseExpansionPreviewRequest): Promise<KnowledgeBaseExpansionPreviewResponse> {
  return request("/knowledge-base/expansion-preview", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createKnowledgeBaseBuild(payload: KnowledgeBaseBuildCreate): Promise<KnowledgeBaseBuildSummary> {
  return request("/knowledge-base/builds", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function runKnowledgeBaseBuild(buildId: string, maxItems = 5): Promise<KnowledgeBaseBuildSummary> {
  return request(`/knowledge-base/builds/${buildId}/run`, {
    method: "POST",
    body: JSON.stringify({ max_items: maxItems, retry_failed: false, stop_on_error: false }),
  });
}

export function getKnowledgeBaseReadiness(buildId: string): Promise<KnowledgeBaseReadinessResponse> {
  return request(`/knowledge-base/builds/${buildId}/readiness`);
}

export function archiveKnowledgeBaseBuild(buildId: string, force = false): Promise<KnowledgeBaseBuildSummary> {
  return request(`/knowledge-base/builds/${buildId}/archive`, {
    method: "POST",
    body: JSON.stringify({ force }),
  });
}

export function restoreKnowledgeBaseBuild(buildId: string): Promise<KnowledgeBaseBuildSummary> {
  return request(`/knowledge-base/builds/${buildId}/restore`, { method: "POST" });
}

export function activateKnowledgeBaseBuild(buildId: string, archivePrevious = false): Promise<KnowledgeBaseInventoryResponse> {
  return request(`/knowledge-base/builds/${buildId}/activate`, {
    method: "POST",
    body: JSON.stringify({ deactivate_previous: true, archive_previous: archivePrevious, force_cross_branch_activation: false }),
  });
}

export function rollbackKnowledgeBasePrimary(payload: KnowledgeBaseRollbackRequest): Promise<KnowledgeBaseInventoryResponse> {
  return request("/knowledge-base/primary/rollback", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
