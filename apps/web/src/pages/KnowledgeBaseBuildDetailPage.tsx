import { useEffect, useState } from "react";

import { ApiError, getKnowledgeBaseActivationDecision, getKnowledgeBaseBuild, getKnowledgeBaseReadiness, recordKnowledgeBaseManualActionEvent, runKnowledgeBaseBuild } from "../api/client";
import type { KnowledgeBaseActivationDecisionResponse, KnowledgeBaseBuildSummary, KnowledgeBaseReadinessResponse } from "../api/types";
import { ConfirmActionModal, type ConfirmActionCheck } from "../components/ConfirmActionModal";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";
import { OperatorLabelControl } from "../components/OperatorLabelControl";
import { kbAuditApprovalHref, kbBuildHref, kbCandidateHref } from "../utils/kbLinks";
import { getOperatorLabel } from "../utils/operator";

export function KnowledgeBaseBuildDetailPage({ buildId }: { buildId: string }) {
  const query = new URLSearchParams(window.location.search);
  const fromApproval = query.get("fromApproval");
  const fromCandidate = query.get("fromCandidate");
  const backHref = fromCandidate ? kbCandidateHref(fromCandidate, fromApproval) : fromApproval ? kbAuditApprovalHref(fromApproval) : "/";
  const backLabel = fromCandidate ? "Back to candidate" : fromApproval ? "Back to approval" : "Back to Analyzer";
  const [summary, setSummary] = useState<KnowledgeBaseBuildSummary | null>(null);
  const [readiness, setReadiness] = useState<KnowledgeBaseReadinessResponse | null>(null);
  const [activation, setActivation] = useState<KnowledgeBaseActivationDecisionResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [pendingRunItems, setPendingRunItems] = useState<number | null>(null);
  const [operatorLabel, setOperatorLabelState] = useState(getOperatorLabel);

  useEffect(() => {
    let isActive = true;
    setIsLoading(true);
    setError(null);
    getKnowledgeBaseBuild(buildId)
      .then((response) => {
        if (!isActive) return;
        setSummary(response);
      })
      .catch((exc: unknown) => {
        if (!isActive) return;
        setError(formatApiError(exc, "Knowledge base build не найден."));
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });
    return () => {
      isActive = false;
    };
  }, [buildId]);

  async function loadReadiness() {
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await getKnowledgeBaseReadiness(buildId);
      setReadiness(response);
      setMessage(response.message);
    } catch (exc) {
      setError(formatApiError(exc, "Не удалось загрузить readiness."));
    } finally {
      setIsBusy(false);
    }
  }

  async function loadActivationDecision() {
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await getKnowledgeBaseActivationDecision(buildId);
      setActivation(response);
      setMessage(response.reason);
    } catch (exc) {
      setError(formatApiError(exc, "Не удалось загрузить activation decision."));
    } finally {
      setIsBusy(false);
    }
  }

  async function runBuild(maxItems: number) {
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      const response = await runKnowledgeBaseBuild(buildId, maxItems);
      setSummary(response);
      setMessage(`Build run requested for ${maxItems} items.`);
    } catch (exc) {
      setError(formatApiError(exc, "Не удалось запустить build."));
    } finally {
      setIsBusy(false);
    }
  }

  async function confirmRunBuild(maxItems: number, checks: ConfirmActionCheck[]) {
    setPendingRunItems(null);
    setIsBusy(true);
    setError(null);
    setMessage(null);
    try {
      await recordKnowledgeBaseManualActionEvent({
        action: "build_run",
        build_id: buildId,
        from_approval: fromApproval,
        from_candidate: fromCandidate,
        max_items: maxItems,
        require_text: "RUN",
        actor: operatorLabel,
        checks: serializeChecks(checks),
        message: `Manual build run confirmed for ${buildId}.`,
      });
      setMessage("Manual confirmation recorded.");
    } catch (exc) {
      setError(formatApiError(exc, "Could not record manual confirmation."));
      setIsBusy(false);
      return;
    }
    setIsBusy(false);
    await runBuild(maxItems);
  }

  const runChecks = summary && pendingRunItems ? buildRunChecks(summary, readiness, pendingRunItems, operatorLabel) : [];

  return (
    <main className="app-shell audit-detail-page">
      <header className="top-bar">
        <div>
          <KbBreadcrumbs
            items={[
              { label: "Analyzer", href: "/" },
              ...(fromApproval ? [{ label: `Approval ${fromApproval}`, href: kbAuditApprovalHref(fromApproval), title: fromApproval, shorten: true }] : []),
              ...(fromCandidate ? [{ label: `Candidate ${fromCandidate}`, href: kbCandidateHref(fromCandidate, fromApproval), title: fromCandidate, shorten: true }] : []),
              { label: `Build ${buildId}`, href: kbBuildHref(buildId, { fromApproval, fromCandidate }), title: buildId, shorten: true },
            ]}
          />
          <h1>Knowledge base build detail</h1>
          <p>Карточка build для проверки solve status, coverage и readiness.</p>
        </div>
        <OperatorLabelControl value={operatorLabel} onChange={setOperatorLabelState} />
        <a className="secondary-button link-button" href={backHref} title={backLabel}>
          Назад к анализатору
        </a>
      </header>

      {isLoading && (
        <section className="panel">
          <p className="muted">Загружаю build...</p>
        </section>
      )}

      {error && (
        <section className="panel job-error">
          <h2>Ошибка</h2>
          <p>{error}</p>
        </section>
      )}

      {message && (
        <section className="panel job-status">
          <strong>{message}</strong>
        </section>
      )}

      {summary && (
        <>
          <section className="panel">
            <div className="panel-header">
              <h2>Build Summary</h2>
              <span className="muted">{summary.build.build_id}</span>
            </div>
            <div className="metric-grid">
              <Metric label="Name" value={summary.build.name} />
              <Metric label="Status" value={summary.build.status} />
              <Metric label="Scope" value={summary.build.scope_id} />
              <Metric label="Config" value={summary.build.config_id} />
              <Metric label="Pack" value={summary.build.pack_id ?? "-"} />
              <Metric label="Batch" value={summary.build.batch_id ? String(summary.build.batch_id) : "-"} />
              <Metric label="Planned" value={String(summary.build.planned_count)} />
              <Metric label="Solved" value={String(summary.build.solved_count)} />
              <Metric label="Failed" value={String(summary.build.failed_count)} />
              <Metric label="Primary" value={String(Boolean(summary.build.is_primary))} />
              <Metric label="Archived" value={String(Boolean(summary.build.is_archived))} />
              <Metric label="Activated from" value={summary.build.activated_from_build_id ?? "-"} />
              <Metric label="Created" value={formatDate(summary.build.created_at)} />
              <Metric label="Updated" value={formatDate(summary.build.updated_at)} />
              <Metric label="Archived at" value={formatDate(summary.build.archived_at)} />
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Operations</h2>
            </div>
            <div className="button-row">
              <button className="secondary-button" type="button" disabled={isBusy} onClick={loadReadiness}>
                Check readiness
              </button>
              <button className="secondary-button" type="button" disabled={isBusy} onClick={loadActivationDecision}>
                Activation decision
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || !summary.build.batch_id || Boolean(summary.build.is_archived)} onClick={() => setPendingRunItems(3)}>
                Run smoke
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || !summary.build.batch_id || Boolean(summary.build.is_archived)} onClick={() => setPendingRunItems(5)}>
                Run next chunk
              </button>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Coverage</h2>
            </div>
            <div className="metric-grid">
              <Metric label="Solved percent" value={formatCoverageValue(summary.coverage.solved_percent)} />
              <Metric label="Quality" value={formatDistribution(summary.coverage.quality_status_distribution)} />
              <Metric label="Source" value={formatDistribution(summary.coverage.solver_source_distribution)} />
              <Metric label="Solver kind" value={formatDistribution(summary.coverage.solver_kind_distribution)} />
              <Metric label="EV source" value={formatDistribution(summary.coverage.ev_source_distribution)} />
              <Metric label="Duplicates" value={String(summary.coverage.duplicate_spot_count ?? "-")} />
            </div>
          </section>

          {readiness && (
            <section className="panel">
              <div className="panel-header">
                <h2>Readiness</h2>
                <span className="muted">{readiness.recommendation}</span>
              </div>
              <p className="muted">{readiness.message}</p>
              <div className="metric-grid">
                <Metric label="Can continue" value={String(readiness.can_continue)} />
                <Metric label="Can activate" value={String(readiness.can_activate)} />
                <Metric label="Remaining" value={String(readiness.remaining_count)} />
                <Metric label="Validated" value={String(readiness.validated_count)} />
                <Metric label="EV-backed" value={String(readiness.ev_backed_count)} />
                <Metric label="Warnings" value={String(readiness.warning_count)} />
              </div>
              {readiness.blocking_reasons.map((reason) => (
                <p className="muted" key={reason}>{reason}</p>
              ))}
            </section>
          )}

          {activation && (
            <section className="panel">
              <div className="panel-header">
                <h2>Activation Decision</h2>
                <span className="muted">{activation.decision}</span>
              </div>
              <p className="muted">{activation.reason}</p>
              <div className="metric-grid">
                <Metric label="Can activate" value={String(activation.can_activate)} />
                <Metric label="Should replace primary" value={String(activation.should_replace_primary)} />
                <Metric label="Current primary" value={activation.current_primary_build_id ?? "-"} />
              </div>
              {activation.warnings.map((warning) => (
                <p className="muted" key={warning}>{warning}</p>
              ))}
            </section>
          )}
          <ConfirmActionModal
            isOpen={pendingRunItems !== null}
            title="Confirm build run"
            message={`Run ${pendingRunItems ?? "-"} items for build ${buildId}.`}
            confirmLabel="Run build"
            danger
            checks={runChecks}
            requireText="RUN"
            onConfirm={() => {
              const maxItems = pendingRunItems;
              if (maxItems) void confirmRunBuild(maxItems, runChecks);
            }}
            onCancel={() => setPendingRunItems(null)}
          />
        </>
      )}
    </main>
  );
}

function buildRunChecks(
  summary: KnowledgeBaseBuildSummary,
  readiness: KnowledgeBaseReadinessResponse | null,
  maxItems: number,
  actor: string,
): ConfirmActionCheck[] {
  return [
    {
      label: "Operator",
      status: "ok",
      message: actor,
    },
    {
      label: "Batch exists",
      status: summary.build.batch_id ? "ok" : "blocked",
      message: summary.build.batch_id ? String(summary.build.batch_id) : "Build has no batch.",
    },
    {
      label: "Build is not archived",
      status: summary.build.is_archived ? "blocked" : "ok",
      message: summary.build.is_archived ? "Restore build before running." : "Build can be run.",
    },
    {
      label: "Readiness loaded",
      status: readiness ? "ok" : "warning",
      message: readiness ? readiness.message : "Check readiness before running for safer decisions.",
    },
    {
      label: "Readiness can continue",
      status: readiness ? (readiness.can_continue ? "ok" : "blocked") : "warning",
      message: readiness ? readiness.recommendation : "Readiness is unknown.",
    },
    {
      label: "Max items",
      status: "ok",
      message: String(maxItems),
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

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value || "-"}</strong>
    </div>
  );
}

function formatDate(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("ru-RU");
}

function formatCoverageValue(value: unknown): string {
  return typeof value === "number" ? `${value.toFixed(1)}%` : "-";
}

function formatDistribution(value: unknown): string {
  if (!value || typeof value !== "object" || Array.isArray(value)) return "-";
  const entries = Object.entries(value as Record<string, unknown>);
  if (entries.length === 0) return "-";
  return entries.map(([key, item]) => `${key}: ${String(item)}`).join(", ");
}

function formatApiError(exc: unknown, fallback: string): string {
  if (exc instanceof ApiError && exc.status === 404) return fallback;
  if (exc instanceof Error) return exc.message;
  return fallback;
}
