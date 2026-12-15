import { useEffect, useState } from "react";

import type { KnowledgeBaseActivationDecisionResponse, KnowledgeBaseBranchCandidateBuildStatusResponse, KnowledgeBaseBranchCandidateFailuresResponse, KnowledgeBaseBranchCandidateListResponse, KnowledgeBaseBranchCandidatePromotionOverrides, KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse, KnowledgeBaseBranchCandidatePromotionPresetsResponse, KnowledgeBaseBranchCandidatePromotionPreviewResponse, KnowledgeBaseBranchCandidateRead, KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse, KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse, KnowledgeBaseCandidatePlanQueueAuditResponse, KnowledgeBaseCandidatePlanQueueBulkActionResponse, KnowledgeBaseCandidatePlanQueueResponse, KnowledgeBaseBranchesResponse, KnowledgeBaseBuildCompareResponse, KnowledgeBaseBuildSummary, KnowledgeBaseCoverageGapsResponse, KnowledgeBaseEventRead, KnowledgeBaseExpansionPreviewResponse, KnowledgeBaseInventoryResponse, KnowledgeBaseNextExpansionsResponse, KnowledgeBasePrimaryAuditResponse, KnowledgeBaseReadinessResponse, KnowledgeBaseScopeRead, SolverConfigRead } from "../api/types";

interface KnowledgeBasePanelProps {
  scopes: KnowledgeBaseScopeRead[];
  builds: KnowledgeBaseBuildSummary[];
  inventory: KnowledgeBaseInventoryResponse | null;
  expansionPreview: KnowledgeBaseExpansionPreviewResponse | null;
  primaryAudit: KnowledgeBasePrimaryAuditResponse | null;
  buildCompare: KnowledgeBaseBuildCompareResponse | null;
  activationDecision: KnowledgeBaseActivationDecisionResponse | null;
  events: KnowledgeBaseEventRead[];
  coverageGaps: KnowledgeBaseCoverageGapsResponse | null;
  nextExpansions: KnowledgeBaseNextExpansionsResponse | null;
  branches: KnowledgeBaseBranchesResponse | null;
  branchCandidates: KnowledgeBaseBranchCandidateListResponse | null;
  planQueue: KnowledgeBaseCandidatePlanQueueResponse | null;
  planQueueAudit: KnowledgeBaseCandidatePlanQueueAuditResponse | null;
  auditApprovals: KnowledgeBaseCandidatePlanQueueAuditApprovalHistoryResponse | null;
  auditApprovalDetail: KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse | null;
  planQueueBulkResult: KnowledgeBaseCandidatePlanQueueBulkActionResponse | null;
  promotionPresets: KnowledgeBaseBranchCandidatePromotionPresetsResponse | null;
  presetRecommendation: KnowledgeBaseBranchCandidatePromotionPresetRecommendationResponse | null;
  candidatePromotionPreview: KnowledgeBaseBranchCandidatePromotionPreviewResponse | null;
  candidateBuildStatus: KnowledgeBaseBranchCandidateBuildStatusResponse | null;
  candidateFailures: KnowledgeBaseBranchCandidateFailuresResponse | null;
  readiness: Record<string, KnowledgeBaseReadinessResponse>;
  configs: SolverConfigRead[];
  message: string | null;
  isBusy: boolean;
  onCreate: (scopeId: string, configId: string, name: string) => void;
  onRun: (buildId: string, maxItems: number) => void;
  onPreviewExpansion: (scopeId: string, configId: string, name: string) => void;
  onAuditPrimary: () => void;
  onCompareBuilds: (buildId: string, otherBuildId: string) => void;
  onLoadActivationDecision: (buildId: string) => void;
  onRollbackPrimary: () => void;
  onLoadNextExpansions: (configId?: string) => void;
  onArchive: (buildId: string) => void;
  onRestore: (buildId: string) => void;
  onActivate: (buildId: string) => void;
  onPreviewCandidatePromotion: (candidateId: string, configId: string, overrides?: KnowledgeBaseBranchCandidatePromotionOverrides) => void;
  onLoadCandidatePlanQueue: (configId: string, includePromoted: boolean) => void;
  onAuditCandidatePlanQueue: (configId: string, intendedAction: "preview_ready" | "promote_ready" | "run_promoted_smoke", limit: number, includePromoted: boolean) => void;
  onLoadCandidateAuditApprovals: (intendedAction?: string, activeOnly?: boolean) => void;
  onInspectCandidateAuditApproval: (token: string) => void;
  onRunCandidatePlanQueueBulkAction: (configId: string, action: "preview_ready" | "promote_ready" | "run_promoted_smoke", limit: number, includePromoted: boolean, auditToken?: string | null) => void;
  onLoadCandidatePresetRecommendation: (candidateId: string, configId: string) => void;
  onSaveCandidatePromotionPlan: (candidateId: string, presetId: string | null, overrides: KnowledgeBaseBranchCandidatePromotionOverrides, notes: string | null) => void;
  onPromoteCandidate: (candidateId: string, configId: string, overrides?: KnowledgeBaseBranchCandidatePromotionOverrides) => void;
  onLoadCandidateBuildStatus: (candidateId: string) => void;
  onRunCandidateBuild: (candidateId: string, mode: "smoke" | "chunk" | "full") => void;
  onLoadCandidateActivationDecision: (candidateId: string) => void;
  onInspectCandidateFailures: (candidateId: string) => void;
  onRetryCandidateFailures: (candidateId: string, runAfterRetry: boolean) => void;
}

export function KnowledgeBasePanel({ scopes, builds, inventory, expansionPreview, primaryAudit, buildCompare, activationDecision, events, coverageGaps, nextExpansions, branches, branchCandidates, planQueue, planQueueAudit, auditApprovals, auditApprovalDetail, planQueueBulkResult, promotionPresets, presetRecommendation, candidatePromotionPreview, candidateBuildStatus, candidateFailures, readiness, configs, message, isBusy, onCreate, onRun, onPreviewExpansion, onAuditPrimary, onCompareBuilds, onLoadActivationDecision, onRollbackPrimary, onLoadNextExpansions, onArchive, onRestore, onActivate, onPreviewCandidatePromotion, onLoadCandidatePlanQueue, onAuditCandidatePlanQueue, onLoadCandidateAuditApprovals, onInspectCandidateAuditApproval, onRunCandidatePlanQueueBulkAction, onLoadCandidatePresetRecommendation, onSaveCandidatePromotionPlan, onPromoteCandidate, onLoadCandidateBuildStatus, onRunCandidateBuild, onLoadCandidateActivationDecision, onInspectCandidateFailures, onRetryCandidateFailures }: KnowledgeBasePanelProps) {
  const [scopeId, setScopeId] = useState("");
  const [configId, setConfigId] = useState("");
  const [name, setName] = useState("First BTN vs BB flop KB");
  const [maxItems, setMaxItems] = useState(5);
  const [showArchived, setShowArchived] = useState(false);
  const [includePromotedPlans, setIncludePromotedPlans] = useState(false);
  const [bulkLimit, setBulkLimit] = useState(3);
  const [bulkIntendedAction, setBulkIntendedAction] = useState<"preview_ready" | "promote_ready" | "run_promoted_smoke">("preview_ready");
  const [approvalActionFilter, setApprovalActionFilter] = useState("");
  const [approvalActiveOnly, setApprovalActiveOnly] = useState(false);
  const [promotionForm, setPromotionForm] = useState({
    presetId: "standard",
    name: "",
    potBb: 6.5,
    maxBoards: 6,
    handsPerBoard: 3,
    maxRunoutsPerBoard: 1,
    boardTextures: "dry,wet,paired",
    heroBuckets: "top_pair,flush_draw,air",
    runoutTextures: "blank,overcard,flush_completing",
    actionLineTags: "",
    rangeProfileId: "",
    notes: "",
  });
  const selectedScopeId = scopeId || scopes[0]?.scope_id || "";
  const selectedConfigId = configId || configs[0]?.config_id || "";
  const visibleBuilds = showArchived ? builds : builds.filter((summary) => !summary.build.is_archived);
  const primaryBuildId = inventory?.primary_build_id ?? "";
  const previousPrimaryBuildId = inventory?.previous_primary_build_ids[0] ?? "";
  const previousPrimary = inventory?.builds.find((item) => item.build_id === previousPrimaryBuildId);
  const canRollback = Boolean(previousPrimaryBuildId && previousPrimary && !previousPrimary.is_archived);
  const expansionGate = primaryAudit ? (primaryAudit.status === "broken" ? "blocked" : primaryAudit.status === "warning" ? "warning" : "allowed") : "unknown";
  const promoteAuditToken = planQueueAudit?.intended_action === "promote_ready" && planQueueAudit.can_run_bulk ? planQueueAudit.audit_token : null;
  const smokeAuditToken = planQueueAudit?.intended_action === "run_promoted_smoke" && planQueueAudit.can_run_bulk ? planQueueAudit.audit_token : null;

  useEffect(() => {
    if (!candidatePromotionPreview) return;
    setPromotionForm((current) => applySavedPromotionPlan(current, candidatePromotionPreview.candidate));
  }, [candidatePromotionPreview?.candidate.candidate_id]);

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Knowledge Base</h2>
        <button className="secondary-button" type="button" disabled={isBusy || !selectedScopeId || !selectedConfigId} onClick={() => onCreate(selectedScopeId, selectedConfigId, name)}>
          Создать KB build
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !selectedScopeId || !selectedConfigId} onClick={() => onPreviewExpansion(selectedScopeId, selectedConfigId, name)}>
          Preview expansion
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !primaryBuildId} onClick={onAuditPrimary}>
          Аудит primary
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !primaryBuildId || !previousPrimaryBuildId} onClick={() => onCompareBuilds(primaryBuildId, previousPrimaryBuildId)}>
          Сравнить с previous
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !canRollback} onClick={onRollbackPrimary}>
          Rollback primary
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onLoadNextExpansions(selectedConfigId)}>
          Next expansions
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onLoadCandidatePlanQueue(selectedConfigId, includePromotedPlans)}>
          Load plan queue
        </button>
      </div>
      <label className="inline-toggle">
        <input type="checkbox" checked={includePromotedPlans} onChange={(event) => setIncludePromotedPlans(event.target.checked)} />
        Include promoted candidate plans
      </label>
      {message && <p className="muted">{message}</p>}
      {inventory && (
        <div className="library-list">
          <strong>Inventory</strong>
          <div className="library-item preview-item">
            <span>primary: {inventory.primary_build_id || "-"}</span>
            <span>primary candidates: {inventory.primary_candidate_ids.join(", ") || "-"}</span>
            <span>active: {inventory.active_build_ids.join(", ") || "-"}</span>
            <span>archived: {inventory.archived_build_ids.length}</span>
            <span>archive suggested: {inventory.recommended_archive_build_ids.join(", ") || "-"}</span>
            <span>solutions: {inventory.solution_counts.total ?? 0}</span>
            <span>real: {inventory.solution_counts.real ?? 0}</span>
            <span>validated: {inventory.solution_counts.validated ?? 0}</span>
            <span>EV-backed: {inventory.solution_counts.ev_backed ?? 0}</span>
            <span>builds: {formatDistribution(inventory.build_status_counts)}</span>
          </div>
          {inventory.warnings.slice(0, 3).map((warning) => (
            <div className="library-item preview-item" key={warning}>
              <span>{warning}</span>
            </div>
          ))}
        </div>
      )}
      {expansionPreview && (
        <div className="preview-block">
          <strong>Expansion preview: {expansionPreview.total_spots} spots / new {expansionPreview.new_spot_count} / existing {expansionPreview.existing_spot_count}</strong>
          <span>solved: {expansionPreview.solved_count}, queued: {expansionPreview.queued_count}, running: {expansionPreview.running_count}, failed: {expansionPreview.failed_count}</span>
          <span>duplicates: {expansionPreview.duplicate_in_preview_count}, archived overlap: {expansionPreview.archived_overlap_count}</span>
          <span>recommendation: {expansionPreview.recommendation}</span>
          <span>board: {formatDistribution(expansionPreview.board_texture_distribution)}</span>
          <span>hero: {formatDistribution(expansionPreview.hero_bucket_distribution)}</span>
          {expansionPreview.warnings.map((warning) => <span key={warning} className="muted">{warning}</span>)}
        </div>
      )}
      {primaryAudit && (
        <div className="preview-block">
          <strong>Primary audit: {primaryAudit.status}</strong>
          <span>Expansion gate: {expansionGate}</span>
          <span>primary: {primaryAudit.primary_build_id || "-"} / previous: {primaryAudit.previous_primary_build_ids.join(", ") || "-"}</span>
          <span>{primaryAudit.recommendation}</span>
          <span>checks: ok {primaryAudit.checks.filter((check) => check.status === "ok").length}, warnings {primaryAudit.checks.filter((check) => check.status === "warning").length}, broken {primaryAudit.checks.filter((check) => check.status === "broken").length}</span>
          <span>samples: {primaryAudit.sample_real_answer_results.length}</span>
          {primaryAudit.checks.filter((check) => check.status !== "ok").slice(0, 4).map((check) => (
            <span key={check.name} className="muted">{check.name}: {check.message}</span>
          ))}
        </div>
      )}
      {events.length > 0 && (
        <div className="preview-block">
          <strong>KB events</strong>
          {events.slice(0, 5).map((event) => (
            <span key={event.id}>{event.event_type}: {event.status} / {event.build_id || "-"} / {event.message}</span>
          ))}
        </div>
      )}
      {coverageGaps && (
        <div className="preview-block">
          <strong>Coverage gaps: {coverageGaps.gate_status}</strong>
          <span>covered scopes: {coverageGaps.covered_scope_ids.join(", ") || "-"}</span>
          <span>missing scopes: {coverageGaps.missing_scope_ids.join(", ") || "-"}</span>
          <span>streets: {formatDistribution(coverageGaps.street_coverage)}</span>
          <span>stacks: {formatDistribution(coverageGaps.stack_depth_coverage)}</span>
          <span>positions: {formatDistribution(coverageGaps.position_family_coverage)}</span>
          {coverageGaps.warnings.slice(0, 3).map((warning) => <span key={warning} className="muted">{warning}</span>)}
        </div>
      )}
      {branches && branches.branches.length > 0 && (
        <div className="preview-block">
          <strong>Coverage branches</strong>
          {branches.branches.map((branch) => (
            <div className="library-item preview-item" key={`${branch.branch_key}-${branch.build_id}`}>
              <strong>{branch.branch_key}</strong>
              <span>{branch.usage_status}{branch.is_primary ? " / primary" : ""}</span>
              <span>build: {branch.build_id}</span>
              <span>{branch.street} / {branch.stack_depth} / {branch.position_family}</span>
              <span>solved: {branch.solved_count}/{branch.planned_count}, validated: {branch.validated_count}, EV: {branch.ev_backed_count}</span>
            </div>
          ))}
        </div>
      )}
      {branchCandidates && branchCandidates.candidates.length > 0 && (
        <div className="preview-block">
          <strong>Branch candidates</strong>
          {branchCandidates.candidates.slice(0, 8).map((candidate) => (
            <div className="library-item preview-item" key={candidate.candidate_id}>
              <strong>{candidate.recommended_scope_name}</strong>
              <span>{candidate.position_family}:{candidate.street}:{candidate.stack_depth}:{candidate.action_line}</span>
              <span>status: {candidate.status}, priority: {candidate.priority}</span>
              <span>saved plan: {candidate.promotion_preset_id || "-"}</span>
              <span>candidate: {candidate.candidate_id}</span>
              <span>source spot: {candidate.source_spot_id || "-"}</span>
              <span>promoted build: {candidate.promoted_build_id || "-"}</span>
              <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onPreviewCandidatePromotion(candidate.candidate_id, selectedConfigId)}>
                Preview promotion
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onLoadCandidatePresetRecommendation(candidate.candidate_id, selectedConfigId)}>
                Recommend preset
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || !candidate.promoted_build_id} onClick={() => onLoadCandidateBuildStatus(candidate.candidate_id)}>
                Check status
              </button>
            </div>
          ))}
        </div>
      )}
      {planQueue && (
        <div className="preview-block">
          <strong>Candidate plan queue</strong>
          <span>ready: {planQueue.ready_count}, blocked: {planQueue.blocked_count}, needs plan: {planQueue.needs_plan_count}, promoted: {planQueue.already_promoted_count}</span>
          <div className="form-grid">
            <label>Bulk limit<input type="number" min="1" max="25" value={bulkLimit} onChange={(event) => setBulkLimit(Math.max(1, Math.min(25, Number(event.target.value) || 3)))} /></label>
            <label>Audit action
              <select value={bulkIntendedAction} onChange={(event) => setBulkIntendedAction(event.target.value as "preview_ready" | "promote_ready" | "run_promoted_smoke")}>
                <option value="preview_ready">preview_ready</option>
                <option value="promote_ready">promote_ready</option>
                <option value="run_promoted_smoke">run_promoted_smoke</option>
              </select>
            </label>
          </div>
          <div className="button-row">
            <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onAuditCandidatePlanQueue(selectedConfigId, bulkIntendedAction, bulkLimit, includePromotedPlans || bulkIntendedAction === "run_promoted_smoke")}>
              Audit queue
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onRunCandidatePlanQueueBulkAction(selectedConfigId, "preview_ready", bulkLimit, includePromotedPlans, null)}>
              Bulk preview ready
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId || !promoteAuditToken} onClick={() => onRunCandidatePlanQueueBulkAction(selectedConfigId, "promote_ready", bulkLimit, includePromotedPlans, promoteAuditToken)}>
              Bulk promote ready
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId || !smokeAuditToken} onClick={() => onRunCandidatePlanQueueBulkAction(selectedConfigId, "run_promoted_smoke", bulkLimit, true, smokeAuditToken)}>
              Bulk run promoted smoke
            </button>
          </div>
          <div className="form-grid">
            <label>Approval action
              <select value={approvalActionFilter} onChange={(event) => setApprovalActionFilter(event.target.value)}>
                <option value="">all</option>
                <option value="preview_ready">preview_ready</option>
                <option value="promote_ready">promote_ready</option>
                <option value="run_promoted_smoke">run_promoted_smoke</option>
              </select>
            </label>
            <label>Active only<input type="checkbox" checked={approvalActiveOnly} onChange={(event) => setApprovalActiveOnly(event.target.checked)} /></label>
          </div>
          <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onLoadCandidateAuditApprovals(approvalActionFilter || undefined, approvalActiveOnly)}>
            Load audit approvals
          </button>
          {planQueueAudit && (
            <div className="library-item preview-item">
              <strong>Queue audit: {planQueueAudit.status}</strong>
              <span>can run bulk: {String(planQueueAudit.can_run_bulk)} / action: {planQueueAudit.intended_action}</span>
              <span>token: {planQueueAudit.audit_token ? `valid until ${planQueueAudit.audit_token_expires_at || "-"}` : "-"}</span>
              <span>{planQueueAudit.recommendation}</span>
              {planQueueAudit.checks.map((check) => (
                <span key={check.name}>{check.status}: {check.name} / {check.message}{check.affected_candidate_ids.length ? ` / ${check.affected_candidate_ids.join(", ")}` : ""}</span>
              ))}
            </div>
          )}
          {planQueueBulkResult && (
            <div className="library-item preview-item">
              <strong>Bulk result: {planQueueBulkResult.action}</strong>
              <span>dry run: {String(planQueueBulkResult.dry_run)}</span>
              <span>processed: {planQueueBulkResult.processed_count}, done: {planQueueBulkResult.done_count}, skipped: {planQueueBulkResult.skipped_count}, failed: {planQueueBulkResult.failed_count}</span>
              {planQueueBulkResult.items.slice(0, 8).map((item) => (
                <span key={`${item.candidate.candidate_id}-${item.status}`}>{item.status}: {item.candidate.recommended_scope_name} / {item.message}</span>
              ))}
              {planQueueBulkResult.warnings.map((warning) => <span key={warning} className="muted">{warning}</span>)}
            </div>
          )}
          {auditApprovals && (
            <div className="library-item preview-item">
              <strong>Audit approvals</strong>
              <span>active: {auditApprovals.active_count}, used: {auditApprovals.used_count}, expired: {auditApprovals.expired_count}</span>
              {auditApprovals.approvals.slice(0, 10).map((approval) => (
                <div className="button-row" key={approval.token}>
                  <span>
                    {approval.intended_action} / {approval.status} / active:{String(approval.is_active)} used:{String(approval.is_used)} expired:{String(approval.is_expired)} / limit:{approval.limit} / created:{approval.created_at} / expires:{approval.expires_at} / used:{approval.used_at || "-"} / candidates:{approval.candidate_ids.slice(0, 3).map((candidateId) => (
                      <a className="entity-link" href={`/kb/branch-candidates/${encodeURIComponent(candidateId)}`} key={candidateId}>{candidateId}</a>
                    ))} / checks:{formatDistribution(approval.check_statuses)}
                  </span>
                  <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onInspectCandidateAuditApproval(approval.token)}>
                    Inspect
                  </button>
                  <a className="secondary-button link-button" href={`/kb/audit-approvals/${encodeURIComponent(approval.token)}`}>
                    Open detail
                  </a>
                </div>
              ))}
            </div>
          )}
          {auditApprovalDetail && (
            <div className="library-item preview-item">
              <strong>Approval detail: {auditApprovalDetail.approval.intended_action}</strong>
              <a className="secondary-button link-button" href={`/kb/audit-approvals/${encodeURIComponent(auditApprovalDetail.approval.token)}`}>
                Open full detail
              </a>
              <span>status: {auditApprovalDetail.approval.status}, active: {String(auditApprovalDetail.approval.is_active)}, used: {String(auditApprovalDetail.approval.is_used)}, expired: {String(auditApprovalDetail.approval.is_expired)}</span>
              <span>candidate ids: {auditApprovalDetail.candidate_ids.length ? auditApprovalDetail.candidate_ids.map((candidateId) => (
                <a className="entity-link" href={`/kb/branch-candidates/${encodeURIComponent(candidateId)}`} key={candidateId}>{candidateId}</a>
              )) : "-"}</span>
              <span>build ids: {auditApprovalDetail.build_ids.length ? auditApprovalDetail.build_ids.map((buildId) => (
                <a className="entity-link" href={`/kb/builds/${encodeURIComponent(buildId)}`} key={buildId}>{buildId}</a>
              )) : "-"}</span>
              <span>related events: {auditApprovalDetail.related_events.length}, bulk events: {auditApprovalDetail.bulk_events.length}</span>
              <span>checks: {formatDistribution(auditApprovalDetail.approval.check_statuses)}</span>
              <span>queue changed: {String(auditApprovalDetail.queue_changed)}, current fingerprint: {auditApprovalDetail.current_queue_fingerprint?.slice(0, 10) || "-"}</span>
              {auditApprovalDetail.queue_diff.slice(0, 8).map((item) => (
                <span key={`${item.candidate_id}-${item.change_type}`}>
                  {item.change_type}: {item.candidate_id} / {item.message}
                </span>
              ))}
              {auditApprovalDetail.messages.slice(0, 5).map((message) => <span key={message}>{message}</span>)}
            </div>
          )}
          {planQueue.items.slice(0, 10).map((item) => (
            <div className="library-item preview-item" key={item.candidate.candidate_id}>
              <strong>{item.candidate.recommended_scope_name}</strong>
              <span>{item.readiness} / action: {item.recommended_action}</span>
              <span>spots: {item.estimated_spots}, can promote: {String(item.can_promote)}</span>
              <span>{item.reason}</span>
              <span>plan: {item.candidate.promotion_preset_id || "-"}</span>
              {item.warnings.slice(0, 2).map((warning) => <span key={warning} className="muted">{warning}</span>)}
              {item.readiness === "ready" && (
                <div className="button-row">
                  <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onPreviewCandidatePromotion(item.candidate.candidate_id, selectedConfigId)}>
                    Preview
                  </button>
                  <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onPromoteCandidate(item.candidate.candidate_id, selectedConfigId)}>
                    Promote
                  </button>
                </div>
              )}
              {item.readiness === "already_promoted" && (
                <div className="button-row">
                  <button className="secondary-button" type="button" disabled={isBusy || !item.candidate.promoted_build_id} onClick={() => onLoadCandidateBuildStatus(item.candidate.candidate_id)}>
                    Check status
                  </button>
                  <button className="secondary-button" type="button" disabled={isBusy || !item.candidate.promoted_build_id} onClick={() => onRunCandidateBuild(item.candidate.candidate_id, "smoke")}>
                    Run smoke
                  </button>
                </div>
              )}
              {item.readiness === "needs_plan" && (
                <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onLoadCandidatePresetRecommendation(item.candidate.candidate_id, selectedConfigId)}>
                  Recommend preset
                </button>
              )}
            </div>
          ))}
        </div>
      )}
      {candidatePromotionPreview && (
        <div className="preview-block">
          <strong>Candidate promotion: {candidatePromotionPreview.candidate.candidate_id}</strong>
          <span>can promote: {String(candidatePromotionPreview.can_promote)}</span>
          <span>request: {candidatePromotionPreview.spot_pack_request ? `${candidatePromotionPreview.spot_pack_request.position_family} / ${candidatePromotionPreview.spot_pack_request.street} / ${candidatePromotionPreview.spot_pack_request.stack_bb}bb` : "-"}</span>
          <span>saved plan: {candidatePromotionPreview.candidate.promotion_preset_id || "-"} / notes: {candidatePromotionPreview.candidate.promotion_notes || "-"}</span>
          <span>spots: {candidatePromotionPreview.preview?.quality.total_spots ?? 0}, boards: {candidatePromotionPreview.preview?.quality.unique_boards ?? 0}, hands: {candidatePromotionPreview.preview?.quality.unique_hero_hands ?? 0}</span>
          <span>batchable: {candidatePromotionPreview.preview?.quality.batchable_count ?? 0}</span>
          {presetRecommendation && presetRecommendation.candidate.candidate_id === candidatePromotionPreview.candidate.candidate_id && (
            <div className="library-item preview-item">
              <strong>Preset recommendation: {presetRecommendation.recommended_preset_id ?? "-"}</strong>
              <span>{presetRecommendation.reason}</span>
              <span>allowed: {presetRecommendation.allowed_preset_ids.join(", ") || "-"}</span>
              <span>blocked: {presetRecommendation.blocked_preset_ids.join(", ") || "-"}</span>
              <span>spots: {Object.entries(presetRecommendation.estimated_spots_by_preset).map(([key, value]) => `${key}:${value}`).join(", ")}</span>
              <button
                className="secondary-button"
                type="button"
                disabled={!presetRecommendation.recommended_preset_id}
                onClick={() => setPromotionForm(applyPromotionPreset(promotionForm, promotionPresets, presetRecommendation.recommended_preset_id || promotionForm.presetId))}
              >
                Apply recommended
              </button>
            </div>
          )}
          <div className="form-grid">
            <label>Preset
              <select value={promotionForm.presetId} onChange={(event) => setPromotionForm(applyPromotionPreset(promotionForm, promotionPresets, event.target.value))}>
                {!promotionPresets && <option value="standard">Standard</option>}
                {(promotionPresets?.presets ?? []).map((preset) => (
                  <option key={preset.preset_id} value={preset.preset_id}>{preset.label}</option>
                ))}
              </select>
            </label>
            <label>Name<input value={promotionForm.name || candidatePromotionPreview.candidate.recommended_scope_name} onChange={(event) => setPromotionForm({ ...promotionForm, name: event.target.value })} /></label>
            <label>Pot bb<input type="number" step="0.5" value={promotionForm.potBb} onChange={(event) => setPromotionForm({ ...promotionForm, potBb: Number(event.target.value) || 6.5 })} /></label>
            <label>Max boards<input type="number" min="1" max="200" value={promotionForm.maxBoards} onChange={(event) => setPromotionForm({ ...promotionForm, maxBoards: Number(event.target.value) || 6 })} /></label>
            <label>Hands/board<input type="number" min="1" max="20" value={promotionForm.handsPerBoard} onChange={(event) => setPromotionForm({ ...promotionForm, handsPerBoard: Number(event.target.value) || 3 })} /></label>
            <label>Board textures<input value={promotionForm.boardTextures} onChange={(event) => setPromotionForm({ ...promotionForm, boardTextures: event.target.value })} /></label>
            <label>Hero buckets<input value={promotionForm.heroBuckets} onChange={(event) => setPromotionForm({ ...promotionForm, heroBuckets: event.target.value })} /></label>
            <label>Runouts<input value={promotionForm.runoutTextures} onChange={(event) => setPromotionForm({ ...promotionForm, runoutTextures: event.target.value })} /></label>
            <label>Action tags<input value={promotionForm.actionLineTags || candidatePromotionPreview.candidate.action_line} onChange={(event) => setPromotionForm({ ...promotionForm, actionLineTags: event.target.value })} /></label>
            <label>Notes<input value={promotionForm.notes} onChange={(event) => setPromotionForm({ ...promotionForm, notes: event.target.value })} /></label>
          </div>
          {candidatePromotionPreview.warnings.map((warning) => <span key={warning} className="muted">{warning}</span>)}
          <button
            className="secondary-button"
            type="button"
            disabled={isBusy || !selectedConfigId}
            onClick={() => onPreviewCandidatePromotion(candidatePromotionPreview.candidate.candidate_id, selectedConfigId, promotionOverrides(promotionForm, candidatePromotionPreview.candidate.recommended_scope_name, candidatePromotionPreview.candidate.action_line))}
          >
            Preview with params
          </button>
          <button
            className="secondary-button"
            type="button"
            disabled={isBusy}
            onClick={() => onSaveCandidatePromotionPlan(candidatePromotionPreview.candidate.candidate_id, promotionForm.presetId || null, promotionOverrides(promotionForm, candidatePromotionPreview.candidate.recommended_scope_name, candidatePromotionPreview.candidate.action_line), promotionForm.notes || null)}
          >
            Save plan
          </button>
          <button
            className="secondary-button"
            type="button"
            disabled={isBusy || !selectedConfigId}
            onClick={() => onLoadCandidatePresetRecommendation(candidatePromotionPreview.candidate.candidate_id, selectedConfigId)}
          >
            Recommend preset
          </button>
          <button
            className="secondary-button"
            type="button"
            disabled={isBusy || !selectedConfigId || !candidatePromotionPreview.can_promote || candidatePromotionPreview.candidate.status === "rejected"}
            onClick={() => onPromoteCandidate(candidatePromotionPreview.candidate.candidate_id, selectedConfigId, promotionOverrides(promotionForm, candidatePromotionPreview.candidate.recommended_scope_name, candidatePromotionPreview.candidate.action_line))}
          >
            Promote to build
          </button>
        </div>
      )}
      {candidateBuildStatus && (
        <div className="preview-block">
          <strong>Candidate workflow: {candidateBuildStatus.candidate.candidate_id}</strong>
          <span>next: {candidateBuildStatus.next_action}</span>
          <span>{candidateBuildStatus.message}</span>
          <span>build: {candidateBuildStatus.build?.build.build_id ?? "-"}</span>
          <span>solved: {candidateBuildStatus.readiness?.solved_count ?? 0}/{candidateBuildStatus.readiness?.planned_count ?? 0}, failed: {candidateBuildStatus.readiness?.failed_count ?? 0}</span>
          <span>readiness: {candidateBuildStatus.readiness?.recommendation ?? "-"}</span>
          <span>activation: {candidateBuildStatus.activation_decision?.decision ?? "-"}</span>
          <div className="button-row">
            <button className="secondary-button" type="button" disabled={isBusy || !candidateBuildStatus.build} onClick={() => onRunCandidateBuild(candidateBuildStatus.candidate.candidate_id, "smoke")}>
              Run smoke
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !candidateBuildStatus.build} onClick={() => onRunCandidateBuild(candidateBuildStatus.candidate.candidate_id, "chunk")}>
              Run chunk
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !candidateBuildStatus.build} onClick={() => onRunCandidateBuild(candidateBuildStatus.candidate.candidate_id, "full")}>
              Run full
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !candidateBuildStatus.build} onClick={() => onLoadCandidateActivationDecision(candidateBuildStatus.candidate.candidate_id)}>
              Activation decision
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || !candidateBuildStatus.build} onClick={() => onInspectCandidateFailures(candidateBuildStatus.candidate.candidate_id)}>
              Inspect failures
            </button>
          </div>
          {candidateBuildStatus.events.slice(0, 4).map((event) => (
            <span key={event.id} className="muted">{event.event_type}: {event.status} / {event.message}</span>
          ))}
        </div>
      )}
      {candidateFailures && (
        <div className="preview-block">
          <strong>Candidate failures: {candidateFailures.failed_count}</strong>
          <span>recommendation: {candidateFailures.recommendation}</span>
          <span>{candidateFailures.message}</span>
          <div className="button-row">
            <button className="secondary-button" type="button" disabled={isBusy || candidateFailures.failed_count === 0} onClick={() => onRetryCandidateFailures(candidateFailures.candidate.candidate_id, false)}>
              Retry failed
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || candidateFailures.failed_count === 0} onClick={() => onRetryCandidateFailures(candidateFailures.candidate.candidate_id, true)}>
              Retry and run chunk
            </button>
          </div>
          {candidateFailures.failed_items.slice(0, 8).map((item) => (
            <div className="library-item preview-item" key={item.batch_item_id}>
              <strong>{item.spot_id}</strong>
              <span>item: {item.batch_item_id}, attempts: {item.attempt_count}</span>
              <span>board: {item.board_cards.join(" ") || "-"}</span>
              <span>hero: {item.hero_cards.join(" ") || "-"}</span>
              <span>{item.error || "no error text"}</span>
            </div>
          ))}
        </div>
      )}
      {nextExpansions && (
        <div className="preview-block">
          <strong>Next expansions: {nextExpansions.gate_status}</strong>
          <span>{nextExpansions.reason}</span>
          {nextExpansions.recommendations.slice(0, 4).map((item) => (
            <div className="library-item preview-item" key={item.scope_id}>
              <strong>{item.name}</strong>
              <span>priority: {item.priority}, risk: {item.risk}, new: {item.estimated_new_spots}, total: {item.estimated_spots}</span>
              <span>{item.reason}</span>
              <div className="button-row">
                <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => onPreviewExpansion(item.scope_id, selectedConfigId, item.name)}>
                  Preview
                </button>
                <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId || item.estimated_new_spots === 0 || nextExpansions.gate_status === "blocked"} onClick={() => onCreate(item.scope_id, selectedConfigId, item.name)}>
                  Create build
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
      {buildCompare && (
        <div className="preview-block">
          <strong>Build compare: {buildCompare.recommendation}</strong>
          <span>{buildCompare.build_id} vs {buildCompare.other_build_id}</span>
          <span>shared: {buildCompare.shared_spot_count}, build-only: {buildCompare.build_only_spot_count}, other-only: {buildCompare.other_only_spot_count}, exact: {buildCompare.shared_exact_solution_count}</span>
          <span>validated: {buildCompare.build_validated_count}/{buildCompare.build_planned_count} vs {buildCompare.other_validated_count}/{buildCompare.other_planned_count}</span>
          <span>EV-backed: {buildCompare.build_ev_backed_count} vs {buildCompare.other_ev_backed_count}</span>
          <span>board delta: {formatDistribution(buildCompare.board_texture_delta)}</span>
          <span>hero delta: {formatDistribution(buildCompare.hero_bucket_delta)}</span>
          {buildCompare.warnings.map((warning) => <span key={warning} className="muted">{warning}</span>)}
        </div>
      )}
      {activationDecision && (
        <div className="preview-block">
          <strong>Activation decision: {activationDecision.decision}</strong>
          <span>build: {activationDecision.build_id} / primary: {activationDecision.current_primary_build_id || "-"}</span>
          <span>can activate: {String(activationDecision.can_activate)}, replace primary: {String(activationDecision.should_replace_primary)}</span>
          <span>{activationDecision.reason}</span>
          {activationDecision.warnings.map((warning) => <span key={warning} className="muted">{warning}</span>)}
        </div>
      )}
      <div className="form-grid">
        <label>
          Scope
          <select value={selectedScopeId} onChange={(event) => setScopeId(event.target.value)}>
            {scopes.map((scope) => <option key={scope.scope_id} value={scope.scope_id}>{scope.name}</option>)}
          </select>
        </label>
        <label>
          Config
          <select value={selectedConfigId} onChange={(event) => setConfigId(event.target.value)}>
            {configs.map((config) => <option key={config.config_id} value={config.config_id}>{config.name}</option>)}
          </select>
        </label>
        <label>
          Name
          <input value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label>
          Run max items
          <input type="number" min="1" max="200" value={maxItems} onChange={(event) => setMaxItems(Number(event.target.value) || 5)} />
        </label>
        <label>
          Show archived
          <input type="checkbox" checked={showArchived} onChange={(event) => setShowArchived(event.target.checked)} />
        </label>
      </div>
      <div className="library-list">
        {visibleBuilds.map((summary) => (
          <BuildRow
            key={summary.build.build_id}
            summary={summary}
            inventory={inventory}
            readiness={readiness[summary.build.build_id]}
            maxItems={maxItems}
            isBusy={isBusy}
            onRun={onRun}
            onArchive={onArchive}
            onRestore={onRestore}
            onActivate={onActivate}
            onLoadActivationDecision={onLoadActivationDecision}
          />
        ))}
        {visibleBuilds.length === 0 && <p className="muted">KB builds пока не созданы.</p>}
      </div>
    </section>
  );
}

function BuildRow({
  summary,
  inventory,
  readiness,
  maxItems,
  isBusy,
  onRun,
  onArchive,
  onRestore,
  onActivate,
  onLoadActivationDecision,
}: {
  summary: KnowledgeBaseBuildSummary;
  inventory: KnowledgeBaseInventoryResponse | null;
  readiness?: KnowledgeBaseReadinessResponse;
  maxItems: number;
  isBusy: boolean;
  onRun: (buildId: string, maxItems: number) => void;
  onArchive: (buildId: string) => void;
  onRestore: (buildId: string) => void;
  onActivate: (buildId: string) => void;
  onLoadActivationDecision: (buildId: string) => void;
}) {
  const coverage = summary.coverage;
  const inventoryBuild = inventory?.builds.find((item) => item.build_id === summary.build.build_id);
  const usageStatus = inventoryBuild?.usage_status ?? (summary.build.is_archived ? "archived" : "unknown");
  return (
    <div className="library-item preview-item">
      <strong>{summary.build.name}</strong>
      {summary.build.is_primary ? <span>primary</span> : null}
      <span>{summary.build.status} / usage: {usageStatus} / planned: {summary.build.planned_count}</span>
      {readiness && <span>readiness: {readiness.recommendation} / remaining: {readiness.remaining_count}</span>}
      {readiness && <span>validated: {readiness.validated_count}, EV-backed: {readiness.ev_backed_count}, unknown: {readiness.unknown_count}, warnings: {readiness.warning_count}</span>}
      {readiness && <span>{readiness.message}</span>}
      {readiness && readiness.blocking_reasons.length > 0 && <span>blocking: {readiness.blocking_reasons.join(", ")}</span>}
      <span>solved: {summary.build.solved_count}, failed: {summary.build.failed_count}</span>
      <span>coverage: {formatCoverage(coverage.solved_percent)}</span>
      <span>quality: {formatDistribution(coverage.quality_status_distribution)}</span>
      <span>source: {formatDistribution(coverage.solver_source_distribution)}</span>
      <span>pack: {summary.build.pack_id ?? "-"}</span>
      <span>batch: {summary.build.batch_id ?? "-"}</span>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy || !summary.build.batch_id || Boolean(summary.build.is_archived) || (readiness ? !readiness.can_continue : false)} onClick={() => onRun(summary.build.build_id, maxItems)}>
          Run next chunk
        </button>
        <button className="secondary-button" type="button" disabled={isBusy || !summary.build.batch_id || Boolean(summary.build.is_archived) || (readiness ? !readiness.can_continue : false)} onClick={() => onRun(summary.build.build_id, 3)}>
          Run smoke
        </button>
        {summary.build.is_archived ? (
          <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onRestore(summary.build.build_id)}>
            Restore
          </button>
        ) : (
          <>
            <button className="secondary-button" type="button" disabled={isBusy || !readiness?.can_activate || Boolean(summary.build.is_primary)} onClick={() => onActivate(summary.build.build_id)}>
              Activate
            </button>
            <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onLoadActivationDecision(summary.build.build_id)}>
              Activation decision
            </button>
            <button className="secondary-button" type="button" disabled={isBusy || Boolean(summary.build.is_primary)} onClick={() => onArchive(summary.build.build_id)}>
              Archive
            </button>
          </>
        )}
      </div>
    </div>
  );
}

function formatCoverage(value: unknown) {
  return typeof value === "number" ? `${value.toFixed(1)}%` : "-";
}

function formatDistribution(value: unknown) {
  if (!value || typeof value !== "object") return "-";
  return Object.entries(value as Record<string, number>).map(([key, count]) => `${key}:${count}`).join(", ");
}

function promotionOverrides(
  form: {
    presetId: string;
    name: string;
    potBb: number;
    maxBoards: number;
    handsPerBoard: number;
    maxRunoutsPerBoard: number;
    boardTextures: string;
    heroBuckets: string;
    runoutTextures: string;
    actionLineTags: string;
    rangeProfileId: string;
    notes: string;
  },
  fallbackName: string,
  fallbackActionLine: string,
): KnowledgeBaseBranchCandidatePromotionOverrides {
  return {
    preset_id: form.presetId || null,
    name: form.name || fallbackName,
    pot_bb: form.potBb,
    max_boards: form.maxBoards,
    hands_per_board: form.handsPerBoard,
    max_runouts_per_board: form.maxRunoutsPerBoard,
    board_textures: csvList(form.boardTextures),
    hero_buckets: csvList(form.heroBuckets),
    runout_textures: csvList(form.runoutTextures),
    action_line_tags: csvList(form.actionLineTags || fallbackActionLine),
    range_profile_id: form.rangeProfileId || null,
  };
}

function applyPromotionPreset(
  form: {
    presetId: string;
    name: string;
    potBb: number;
    maxBoards: number;
    handsPerBoard: number;
    maxRunoutsPerBoard: number;
    boardTextures: string;
    heroBuckets: string;
    runoutTextures: string;
    actionLineTags: string;
    rangeProfileId: string;
    notes: string;
  },
  presets: KnowledgeBaseBranchCandidatePromotionPresetsResponse | null,
  presetId: string,
) {
  const preset = presets?.presets.find((item) => item.preset_id === presetId);
  if (!preset) return { ...form, presetId };
  const overrides = preset.overrides;
  return {
    ...form,
    presetId,
    potBb: overrides.pot_bb ?? form.potBb,
    maxBoards: overrides.max_boards ?? form.maxBoards,
    handsPerBoard: overrides.hands_per_board ?? form.handsPerBoard,
    maxRunoutsPerBoard: overrides.max_runouts_per_board ?? form.maxRunoutsPerBoard,
    boardTextures: overrides.board_textures?.join(",") ?? form.boardTextures,
    heroBuckets: overrides.hero_buckets?.join(",") ?? form.heroBuckets,
    runoutTextures: overrides.runout_textures?.join(",") ?? form.runoutTextures,
    actionLineTags: overrides.action_line_tags?.join(",") ?? form.actionLineTags,
    rangeProfileId: overrides.range_profile_id ?? form.rangeProfileId,
  };
}

function applySavedPromotionPlan(
  form: {
    presetId: string;
    name: string;
    potBb: number;
    maxBoards: number;
    handsPerBoard: number;
    maxRunoutsPerBoard: number;
    boardTextures: string;
    heroBuckets: string;
    runoutTextures: string;
    actionLineTags: string;
    rangeProfileId: string;
    notes: string;
  },
  candidate: KnowledgeBaseBranchCandidateRead,
) {
  const overrides = candidate.promotion_overrides as KnowledgeBaseBranchCandidatePromotionOverrides;
  if (!candidate.promotion_preset_id && Object.keys(candidate.promotion_overrides ?? {}).length === 0 && !candidate.promotion_notes) return form;
  return {
    ...form,
    presetId: candidate.promotion_preset_id || form.presetId,
    name: overrides.name ?? form.name,
    potBb: overrides.pot_bb ?? form.potBb,
    maxBoards: overrides.max_boards ?? form.maxBoards,
    handsPerBoard: overrides.hands_per_board ?? form.handsPerBoard,
    maxRunoutsPerBoard: overrides.max_runouts_per_board ?? form.maxRunoutsPerBoard,
    boardTextures: overrides.board_textures?.join(",") ?? form.boardTextures,
    heroBuckets: overrides.hero_buckets?.join(",") ?? form.heroBuckets,
    runoutTextures: overrides.runout_textures?.join(",") ?? form.runoutTextures,
    actionLineTags: overrides.action_line_tags?.join(",") ?? form.actionLineTags,
    rangeProfileId: overrides.range_profile_id ?? form.rangeProfileId,
    notes: candidate.promotion_notes ?? form.notes,
  };
}

function csvList(value: string): string[] {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}
