import { useEffect, useMemo, useState } from "react";

import {
  ApiError,
  getKnowledgeBaseBranchCandidate,
  getKnowledgeBaseBranchCandidateActivationDecision,
  getKnowledgeBaseBranchCandidateBuildStatus,
  getKnowledgeBaseBranchCandidateFailures,
  getKnowledgeBaseBranchCandidatePromotionPresets,
  listSpotLibraryConfigs,
  previewKnowledgeBaseBranchCandidatePromotion,
  promoteKnowledgeBaseBranchCandidate,
  recordKnowledgeBaseManualActionEvent,
  runKnowledgeBaseBranchCandidateBuild,
  saveKnowledgeBaseBranchCandidatePromotionPlan,
  updateKnowledgeBaseBranchCandidate,
} from "../api/client";
import type {
  KnowledgeBaseBranchCandidateBuildStatusResponse,
  KnowledgeBaseBranchCandidateFailuresResponse,
  KnowledgeBaseBranchCandidatePromotionPreviewResponse,
  KnowledgeBaseBranchCandidatePromotionResponse,
  KnowledgeBaseBranchCandidatePromotionPresetsResponse,
  KnowledgeBaseBranchCandidateRead,
  SolverConfigRead,
} from "../api/types";
import { ConfirmActionModal, type ConfirmActionCheck } from "../components/ConfirmActionModal";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";
import { OperatorLabelControl } from "../components/OperatorLabelControl";
import { kbAuditApprovalHref, kbBuildHref, kbCandidateHref } from "../utils/kbLinks";
import { getOperatorLabel } from "../utils/operator";

type CandidateStatus = "draft" | "planned" | "promoted" | "rejected";
type PendingCandidateAction = { type: "promote" } | { type: "run"; mode: "smoke" | "chunk" | "full" };

const CANDIDATE_STATUSES: CandidateStatus[] = ["draft", "planned", "promoted", "rejected"];

export function BranchCandidateDetailPage({ candidateId }: { candidateId: string }) {
  const fromApproval = new URLSearchParams(window.location.search).get("fromApproval");
  const backHref = fromApproval ? kbAuditApprovalHref(fromApproval) : "/";
  const backLabel = fromApproval ? "Back to approval" : "Back to Analyzer";
  const [candidate, setCandidate] = useState<KnowledgeBaseBranchCandidateRead | null>(null);
  const [configs, setConfigs] = useState<SolverConfigRead[]>([]);
  const [presets, setPresets] = useState<KnowledgeBaseBranchCandidatePromotionPresetsResponse | null>(null);
  const [buildStatus, setBuildStatus] = useState<KnowledgeBaseBranchCandidateBuildStatusResponse | null>(null);
  const [failures, setFailures] = useState<KnowledgeBaseBranchCandidateFailuresResponse | null>(null);
  const [preview, setPreview] = useState<KnowledgeBaseBranchCandidatePromotionPreviewResponse | null>(null);
  const [promotion, setPromotion] = useState<KnowledgeBaseBranchCandidatePromotionResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [metadataForm, setMetadataForm] = useState({ status: "planned" as CandidateStatus, priority: 50, reason: "" });
  const [planForm, setPlanForm] = useState({ presetId: "", overridesJson: "{}", notes: "" });
  const [actionForm, setActionForm] = useState({ configId: "", autoRun: false, maxItems: 5 });
  const [pendingAction, setPendingAction] = useState<PendingCandidateAction | null>(null);
  const [operatorLabel, setOperatorLabelState] = useState(getOperatorLabel);

  const presetOptions = useMemo(() => presets?.presets ?? [], [presets]);
  const selectedConfigId = actionForm.configId || configs[0]?.config_id || "";

  useEffect(() => {
    let isActive = true;
    setIsLoading(true);
    setError(null);
    Promise.all([
      getKnowledgeBaseBranchCandidate(candidateId),
      listSpotLibraryConfigs().catch(() => [] as SolverConfigRead[]),
      getKnowledgeBaseBranchCandidatePromotionPresets().catch(() => null),
    ])
      .then(([candidateResponse, configResponse, presetResponse]) => {
        if (!isActive) return;
        setCandidate(candidateResponse);
        setConfigs(configResponse);
        setPresets(presetResponse);
        setActionForm((current) => ({ ...current, configId: current.configId || configResponse[0]?.config_id || "" }));
        syncForms(candidateResponse);
      })
      .catch((exc: unknown) => {
        if (!isActive) return;
        setError(formatApiError(exc, "Branch candidate not found."));
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });
    return () => {
      isActive = false;
    };
  }, [candidateId]);

  function syncForms(next: KnowledgeBaseBranchCandidateRead) {
    setMetadataForm({
      status: next.status as CandidateStatus,
      priority: next.priority,
      reason: next.reason ?? "",
    });
    setPlanForm({
      presetId: next.promotion_preset_id ?? "",
      overridesJson: JSON.stringify(next.promotion_overrides ?? {}, null, 2),
      notes: next.promotion_notes ?? "",
    });
  }

  async function refreshCandidate() {
    const next = await getKnowledgeBaseBranchCandidate(candidateId);
    setCandidate(next);
    syncForms(next);
    return next;
  }

  async function saveMetadata() {
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await updateKnowledgeBaseBranchCandidate(candidateId, {
        status: metadataForm.status,
        priority: metadataForm.priority,
        reason: metadataForm.reason || null,
      });
      setCandidate(updated);
      syncForms(updated);
      setMessage("Candidate metadata saved.");
    } catch (exc) {
      setError(formatApiError(exc, "Could not save candidate metadata."));
    } finally {
      setIsBusy(false);
    }
  }

  async function savePlan() {
    const overrides = parseJsonObject(planForm.overridesJson);
    if (!overrides.ok) {
      setError(overrides.message);
      return;
    }
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await saveKnowledgeBaseBranchCandidatePromotionPlan(candidateId, {
        preset_id: planForm.presetId || null,
        overrides: overrides.value,
        notes: planForm.notes || null,
      });
      setCandidate(updated);
      syncForms(updated);
      setMessage("Promotion plan saved.");
    } catch (exc) {
      setError(formatApiError(exc, "Could not save promotion plan."));
    } finally {
      setIsBusy(false);
    }
  }

  async function runPromotionPreview() {
    const overrides = parseJsonObject(planForm.overridesJson);
    if (!overrides.ok) {
      setError(overrides.message);
      return;
    }
    if (!selectedConfigId) {
      setError("Select solver config before preview.");
      return;
    }
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const response = await previewKnowledgeBaseBranchCandidatePromotion(candidateId, {
        ...overrides.value,
        preset_id: planForm.presetId || null,
        config_id: selectedConfigId,
      });
      setPreview(response);
      setMessage(response.can_promote ? "Promotion preview is ready." : "Promotion preview has blockers.");
    } catch (exc) {
      setError(formatApiError(exc, "Could not preview promotion."));
    } finally {
      setIsBusy(false);
    }
  }

  async function promoteCandidate() {
    const overrides = parseJsonObject(planForm.overridesJson);
    if (!overrides.ok) {
      setError(overrides.message);
      return;
    }
    if (!selectedConfigId) {
      setError("Select solver config before promote.");
      return;
    }
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const response = await promoteKnowledgeBaseBranchCandidate(candidateId, {
        ...overrides.value,
        preset_id: planForm.presetId || null,
        config_id: selectedConfigId,
        auto_run: actionForm.autoRun,
        max_items: actionForm.maxItems,
      });
      setPromotion(response);
      setPreview(response.preview);
      setBuildStatus(null);
      setFailures(null);
      setCandidate(response.candidate);
      syncForms(response.candidate);
      setMessage(response.message);
    } catch (exc) {
      setError(formatApiError(exc, "Could not promote candidate."));
    } finally {
      setIsBusy(false);
    }
  }

  async function loadBuildStatus() {
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const response = await getKnowledgeBaseBranchCandidateBuildStatus(candidateId);
      setBuildStatus(response);
      setCandidate(response.candidate);
      syncForms(response.candidate);
      setMessage(response.message);
    } catch (exc) {
      setError(formatApiError(exc, "Could not load build status."));
    } finally {
      setIsBusy(false);
    }
  }

  async function loadActivationDecision() {
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const response = await getKnowledgeBaseBranchCandidateActivationDecision(candidateId);
      setBuildStatus(response);
      setCandidate(response.candidate);
      syncForms(response.candidate);
      setMessage(response.message);
    } catch (exc) {
      setError(formatApiError(exc, "Could not load activation decision."));
    } finally {
      setIsBusy(false);
    }
  }

  async function inspectFailures() {
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const response = await getKnowledgeBaseBranchCandidateFailures(candidateId);
      setFailures(response);
      setMessage(response.message);
    } catch (exc) {
      setError(formatApiError(exc, "Could not load failures."));
    } finally {
      setIsBusy(false);
    }
  }

  async function runBuild(mode: "smoke" | "chunk" | "full") {
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      const response = await runKnowledgeBaseBranchCandidateBuild(candidateId, { mode, max_items: mode === "full" ? 50 : 5 });
      setBuildStatus(response);
      setCandidate(response.candidate);
      syncForms(response.candidate);
      setMessage(response.message);
    } catch (exc) {
      setError(formatApiError(exc, "Could not run candidate build."));
    } finally {
      setIsBusy(false);
    }
  }

  function candidateActionModal() {
    if (!pendingAction || !candidate) return null;
    if (pendingAction.type === "promote") {
      const checks = buildPromoteChecks(candidate, selectedConfigId, preview, operatorLabel);
      return {
        title: "Confirm candidate promotion",
        message: `Promote candidate ${candidate.candidate_id} with config ${selectedConfigId || "-"}.`,
        confirmLabel: "Promote candidate",
        requireText: "PROMOTE",
        checks,
        onConfirm: () => void confirmPromote(checks),
      };
    }
    const checks = buildCandidateRunChecks(candidate, buildStatus, pendingAction.mode, operatorLabel);
    return {
      title: "Confirm candidate build run",
      message: `Run ${pendingAction.mode} for candidate ${candidate.candidate_id}.`,
      confirmLabel: `Run ${pendingAction.mode}`,
      requireText: "RUN",
      checks,
      onConfirm: () => void confirmRun(pendingAction.mode, checks),
    };
  }

  const modal = candidateActionModal();

  async function confirmPromote(checks: ConfirmActionCheck[]) {
    if (!candidate) return;
    setPendingAction(null);
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      await recordKnowledgeBaseManualActionEvent({
        action: "candidate_promote",
        candidate_id: candidate.candidate_id,
        from_approval: fromApproval,
        require_text: "PROMOTE",
        actor: operatorLabel,
        checks: serializeChecks(checks),
        message: `Manual candidate promote confirmed for ${candidate.candidate_id}.`,
      });
      setMessage("Manual confirmation recorded.");
    } catch (exc) {
      setError(formatApiError(exc, "Could not record manual confirmation."));
      setIsBusy(false);
      return;
    }
    setIsBusy(false);
    await promoteCandidate();
  }

  async function confirmRun(mode: "smoke" | "chunk" | "full", checks: ConfirmActionCheck[]) {
    if (!candidate) return;
    const maxItems = mode === "full" ? 50 : 5;
    setPendingAction(null);
    setIsBusy(true);
    setMessage(null);
    setError(null);
    try {
      await recordKnowledgeBaseManualActionEvent({
        action: "candidate_build_run",
        candidate_id: candidate.candidate_id,
        build_id: candidate.promoted_build_id,
        from_approval: fromApproval,
        from_candidate: candidate.candidate_id,
        mode,
        max_items: maxItems,
        require_text: "RUN",
        actor: operatorLabel,
        checks: serializeChecks(checks),
        message: `Manual candidate build ${mode} confirmed for ${candidate.candidate_id}.`,
      });
      setMessage("Manual confirmation recorded.");
    } catch (exc) {
      setError(formatApiError(exc, "Could not record manual confirmation."));
      setIsBusy(false);
      return;
    }
    setIsBusy(false);
    await runBuild(mode);
  }

  return (
    <main className="app-shell audit-detail-page">
      <header className="top-bar">
        <div>
          <KbBreadcrumbs
            items={[
              { label: "Analyzer", href: "/" },
              ...(fromApproval ? [{ label: `Approval ${fromApproval}`, href: kbAuditApprovalHref(fromApproval), title: fromApproval, shorten: true }] : []),
              { label: `Candidate ${candidateId}`, href: kbCandidateHref(candidateId, fromApproval), title: candidateId, shorten: true },
            ]}
          />
          <h1>Branch candidate detail</h1>
          <p>Edit the candidate, preview promotion, promote to a build, then continue the investigation.</p>
        </div>
        <OperatorLabelControl value={operatorLabel} onChange={setOperatorLabelState} />
        <a className="secondary-button link-button" href={backHref} title={backLabel}>
          {backLabel}
        </a>
      </header>

      {isLoading && (
        <section className="panel">
          <p className="muted">Loading branch candidate...</p>
        </section>
      )}

      {error && (
        <section className="panel job-error">
          <h2>Error</h2>
          <p>{error}</p>
        </section>
      )}

      {message && (
        <section className="panel job-status">
          <strong>{message}</strong>
        </section>
      )}

      {candidate && (
        <>
          <CandidateSummary candidate={candidate} fromApproval={fromApproval} />

          <section className="panel">
            <div className="panel-header">
              <h2>Metadata Editor</h2>
            </div>
            <div className="form-grid">
              <label>
                Status
                <select value={metadataForm.status} onChange={(event) => setMetadataForm((current) => ({ ...current, status: event.target.value as CandidateStatus }))}>
                  {CANDIDATE_STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
                </select>
              </label>
              <label>
                Priority
                <input min={0} max={100} type="number" value={metadataForm.priority} onChange={(event) => setMetadataForm((current) => ({ ...current, priority: Number(event.target.value) }))} />
              </label>
              <label>
                Reason
                <input value={metadataForm.reason} onChange={(event) => setMetadataForm((current) => ({ ...current, reason: event.target.value }))} />
              </label>
            </div>
            <div className="button-row">
              <button className="primary-button" type="button" disabled={isBusy} onClick={saveMetadata}>Save metadata</button>
              <button className="secondary-button" type="button" disabled={isBusy} onClick={refreshCandidate}>Refresh candidate</button>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Promotion Plan Editor</h2>
            </div>
            <div className="form-grid">
              <label>
                Preset
                <select value={planForm.presetId} onChange={(event) => setPlanForm((current) => ({ ...current, presetId: event.target.value }))}>
                  <option value="">none</option>
                  {presetOptions.map((preset) => <option key={preset.preset_id} value={preset.preset_id}>{preset.preset_id} - {preset.label}</option>)}
                </select>
              </label>
              <label>
                Config
                <select value={selectedConfigId} onChange={(event) => setActionForm((current) => ({ ...current, configId: event.target.value }))}>
                  <option value="">select config</option>
                  {configs.map((config) => <option key={config.config_id} value={config.config_id}>{config.name} / {config.solver_kind}</option>)}
                </select>
              </label>
              <label>
                Notes
                <input value={planForm.notes} onChange={(event) => setPlanForm((current) => ({ ...current, notes: event.target.value }))} />
              </label>
            </div>
            <label className="full-width-label">
              Overrides JSON
              <textarea value={planForm.overridesJson} onChange={(event) => setPlanForm((current) => ({ ...current, overridesJson: event.target.value }))} />
            </label>
            <div className="button-row">
              <button className="primary-button" type="button" disabled={isBusy} onClick={savePlan}>Save plan</button>
              <button className="secondary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={runPromotionPreview}>Preview promotion</button>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Promote Candidate</h2>
            </div>
            <div className="form-grid">
              <label className="toggle-inline">
                <input type="checkbox" checked={actionForm.autoRun} onChange={(event) => setActionForm((current) => ({ ...current, autoRun: event.target.checked }))} />
                Auto run after promote
              </label>
              <label>
                Max items
                <input min={1} max={200} type="number" value={actionForm.maxItems} onChange={(event) => setActionForm((current) => ({ ...current, maxItems: Number(event.target.value) }))} />
              </label>
            </div>
            <div className="button-row">
              <button className="primary-button" type="button" disabled={isBusy || !selectedConfigId} onClick={() => setPendingAction({ type: "promote" })}>Promote candidate</button>
              {candidate.promoted_build_id && <a className="secondary-button link-button" href={kbBuildHref(candidate.promoted_build_id, { fromApproval, fromCandidate: candidate.candidate_id })}>Open promoted build</a>}
            </div>
          </section>

          {preview && <PromotionPreviewPanel preview={preview} />}
          {promotion && <PromotionResultPanel promotion={promotion} fromApproval={fromApproval} />}

          <section className="panel">
            <div className="panel-header">
              <h2>Operations</h2>
            </div>
            <div className="button-row">
              <button className="secondary-button" type="button" disabled={isBusy} onClick={loadBuildStatus}>Load build status</button>
              <button className="secondary-button" type="button" disabled={isBusy || !candidate.promoted_build_id} onClick={inspectFailures}>Inspect failures</button>
              <button className="secondary-button" type="button" disabled={isBusy || !candidate.promoted_build_id} onClick={loadActivationDecision}>Activation decision</button>
              <button className="secondary-button" type="button" disabled={isBusy || !candidate.promoted_build_id} onClick={() => setPendingAction({ type: "run", mode: "smoke" })}>Run smoke</button>
              <button className="secondary-button" type="button" disabled={isBusy || !candidate.promoted_build_id} onClick={() => setPendingAction({ type: "run", mode: "chunk" })}>Run chunk</button>
            </div>
          </section>

          {buildStatus && <CandidateBuildStatusPanel status={buildStatus} fromApproval={fromApproval} fromCandidate={candidate.candidate_id} />}
          {failures && <CandidateFailuresPanel failures={failures} />}
          {modal && (
            <ConfirmActionModal
              isOpen={Boolean(pendingAction)}
              title={modal.title}
              message={modal.message}
              confirmLabel={modal.confirmLabel}
              danger
              checks={modal.checks}
              requireText={modal.requireText}
              onConfirm={modal.onConfirm}
              onCancel={() => setPendingAction(null)}
            />
          )}
        </>
      )}
    </main>
  );
}

function buildPromoteChecks(
  candidate: KnowledgeBaseBranchCandidateRead,
  configId: string,
  preview: KnowledgeBaseBranchCandidatePromotionPreviewResponse | null,
  actor: string,
): ConfirmActionCheck[] {
  return [
    {
      label: "Operator",
      status: "ok",
      message: actor,
    },
    {
      label: "Solver config selected",
      status: configId ? "ok" : "blocked",
      message: configId || "Select config before promoting.",
    },
    {
      label: "Promotion preview",
      status: preview ? (preview.can_promote ? "ok" : "blocked") : "warning",
      message: preview ? (preview.can_promote ? "Preview allows promotion." : "Preview has blockers.") : "Preview was not run in this session.",
    },
    {
      label: "Candidate status",
      status: candidate.status === "rejected" ? "warning" : "ok",
      message: candidate.status,
    },
    {
      label: "Existing promoted build",
      status: candidate.promoted_build_id ? "warning" : "ok",
      message: candidate.promoted_build_id ? `Already linked to ${candidate.promoted_build_id}.` : "No promoted build linked.",
    },
  ];
}

function serializeChecks(checks: ConfirmActionCheck[]): Array<Record<string, unknown>> {
  return checks.map((check) => ({
    label: check.label,
    status: check.status,
    message: check.message ?? null,
  }));
}

function buildCandidateRunChecks(
  candidate: KnowledgeBaseBranchCandidateRead,
  buildStatus: KnowledgeBaseBranchCandidateBuildStatusResponse | null,
  mode: string,
  actor: string,
): ConfirmActionCheck[] {
  const readiness = buildStatus?.readiness;
  return [
    {
      label: "Operator",
      status: "ok",
      message: actor,
    },
    {
      label: "Promoted build exists",
      status: candidate.promoted_build_id ? "ok" : "blocked",
      message: candidate.promoted_build_id ?? "Promote candidate before running.",
    },
    {
      label: "Build status loaded",
      status: buildStatus ? "ok" : "warning",
      message: buildStatus ? buildStatus.message : "Load build status first for safer run decisions.",
    },
    {
      label: "Readiness can continue",
      status: readiness ? (readiness.can_continue ? "ok" : "blocked") : "warning",
      message: readiness ? readiness.message : "Readiness is unknown.",
    },
    {
      label: "Run mode",
      status: "ok",
      message: `${mode}, max items ${mode === "full" ? 50 : 5}`,
    },
  ];
}

function CandidateSummary({ candidate, fromApproval }: { candidate: KnowledgeBaseBranchCandidateRead; fromApproval: string | null }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Candidate Summary</h2>
        <span className="muted">{candidate.candidate_id}</span>
      </div>
      <div className="metric-grid">
        <Metric label="Status" value={candidate.status} />
        <Metric label="Scope" value={candidate.recommended_scope_name} />
        <Metric label="Priority" value={String(candidate.priority)} />
        <Metric label="Position" value={candidate.position_family} />
        <Metric label="Street" value={candidate.street} />
        <Metric label="Stack" value={candidate.stack_depth} />
        <Metric label="Action line" value={candidate.action_line} />
        <Metric label="Preset" value={candidate.promotion_preset_id ?? "-"} />
        <Metric label="Promoted build" value={candidate.promoted_build_id ?? "-"} />
        <Metric label="Created" value={formatDate(candidate.created_at)} />
        <Metric label="Updated" value={formatDate(candidate.updated_at)} />
        <Metric label="Source spot" value={candidate.source_spot_id ?? "-"} />
      </div>
      {candidate.reason && <p className="muted">{candidate.reason}</p>}
      {candidate.promotion_notes && <p className="muted">Plan notes: {candidate.promotion_notes}</p>}
      {candidate.promoted_build_id && (
        <p>
          <a className="secondary-button link-button" href={kbBuildHref(candidate.promoted_build_id, { fromApproval, fromCandidate: candidate.candidate_id })}>
            Open promoted build
          </a>
        </p>
      )}
    </section>
  );
}

function PromotionPreviewPanel({ preview }: { preview: KnowledgeBaseBranchCandidatePromotionPreviewResponse }) {
  const quality = preview.preview?.quality;
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Promotion Preview</h2>
        <span className="muted">can promote: {String(preview.can_promote)}</span>
      </div>
      <div className="metric-grid">
        <Metric label="Total spots" value={String(quality?.total_spots ?? "-")} />
        <Metric label="Batchable" value={String(quality?.batchable_count ?? "-")} />
        <Metric label="Unique boards" value={String(quality?.unique_boards ?? "-")} />
        <Metric label="Unique hero hands" value={String(quality?.unique_hero_hands ?? "-")} />
        <Metric label="Solved" value={String(quality?.solved_count ?? "-")} />
        <Metric label="Warnings" value={String((quality?.warnings ?? preview.warnings).length)} />
      </div>
      {[...preview.warnings, ...(quality?.warnings ?? [])].map((warning) => <p className="muted" key={warning}>{warning}</p>)}
    </section>
  );
}

function PromotionResultPanel({ promotion, fromApproval }: { promotion: KnowledgeBaseBranchCandidatePromotionResponse; fromApproval: string | null }) {
  const buildId = promotion.build.build.build_id;
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Promotion Result</h2>
        <span className="muted">{promotion.created ? "created" : "existing"}</span>
      </div>
      <p className="muted">{promotion.message}</p>
      <div className="button-row">
        <a className="secondary-button link-button" href={kbBuildHref(buildId, { fromApproval, fromCandidate: promotion.candidate.candidate_id })}>
          Open build {buildId}
        </a>
      </div>
    </section>
  );
}

function CandidateBuildStatusPanel({ status, fromApproval, fromCandidate }: { status: KnowledgeBaseBranchCandidateBuildStatusResponse; fromApproval: string | null; fromCandidate: string }) {
  const buildId = status.build?.build.build_id;
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Build Status</h2>
        <span className="muted">{status.next_action}</span>
      </div>
      <p className="muted">{status.message}</p>
      <div className="metric-grid">
        <Metric label="Build" value={buildId ?? "-"} />
        <Metric label="Status" value={status.build?.build.status ?? "-"} />
        <Metric label="Planned" value={String(status.build?.build.planned_count ?? "-")} />
        <Metric label="Solved" value={String(status.build?.build.solved_count ?? "-")} />
        <Metric label="Failed" value={String(status.build?.build.failed_count ?? "-")} />
        <Metric label="Readiness" value={status.readiness?.recommendation ?? "-"} />
        <Metric label="Remaining" value={String(status.readiness?.remaining_count ?? "-")} />
        <Metric label="Can continue" value={String(status.readiness?.can_continue ?? false)} />
        <Metric label="Can activate" value={String(status.readiness?.can_activate ?? false)} />
      </div>
      {buildId && (
        <p>
          <a className="secondary-button link-button" href={kbBuildHref(buildId, { fromApproval, fromCandidate })}>Open build detail</a>
        </p>
      )}
      {status.activation_decision && <p className="muted">Activation: {status.activation_decision.decision} / {status.activation_decision.reason}</p>}
      {status.events.slice(0, 6).map((event) => (
        <p className="muted" key={event.id}>{event.event_type}: {event.status} / {event.message}</p>
      ))}
    </section>
  );
}

function CandidateFailuresPanel({ failures }: { failures: KnowledgeBaseBranchCandidateFailuresResponse }) {
  return (
    <section className="panel wide-panel">
      <div className="panel-header">
        <h2>Failures</h2>
        <span className="muted">{failures.recommendation}</span>
      </div>
      <p className="muted">{failures.message}</p>
      {failures.failed_items.length === 0 ? (
        <p className="muted">No failures.</p>
      ) : (
        <div className="audit-event-table">
          <div className="table-heading">Item</div>
          <div className="table-heading">Spot</div>
          <div className="table-heading">Status</div>
          <div className="table-heading">Attempts</div>
          <div className="table-heading">Cards</div>
          <div className="table-heading">Error</div>
          {failures.failed_items.map((item) => (
            <div className="audit-event-row" key={item.batch_item_id}>
              <span>{item.batch_item_id}</span>
              <span>{item.spot_id}</span>
              <span>{item.status}</span>
              <span>{item.attempt_count}</span>
              <span>{[...item.hero_cards, ...item.board_cards].join(" ") || "-"}</span>
              <span>{item.error || "-"}</span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value || "-"}</strong>
    </div>
  );
}

function parseJsonObject(raw: string): { ok: true; value: Record<string, unknown> } | { ok: false; message: string } {
  if (!raw.trim()) return { ok: true, value: {} };
  try {
    const value = JSON.parse(raw) as unknown;
    if (!value || typeof value !== "object" || Array.isArray(value)) {
      return { ok: false, message: "Overrides JSON must be an object." };
    }
    return { ok: true, value: value as Record<string, unknown> };
  } catch (exc) {
    return { ok: false, message: exc instanceof Error ? `Invalid overrides JSON: ${exc.message}` : "Invalid overrides JSON." };
  }
}

function formatDate(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("ru-RU");
}

function formatApiError(exc: unknown, fallback: string): string {
  if (exc instanceof ApiError && exc.status === 404) return fallback;
  if (exc instanceof Error) return exc.message;
  return fallback;
}
