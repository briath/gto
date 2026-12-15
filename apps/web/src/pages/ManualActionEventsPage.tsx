import { useEffect, useState } from "react";

import { listKnowledgeBaseManualActionEvents } from "../api/client";
import type { KnowledgeBaseEventRead, KnowledgeBaseManualActionEventHistoryResponse } from "../api/types";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";
import { kbAuditApprovalHref, kbBuildHref, kbCandidateHref } from "../utils/kbLinks";

type ManualAction = "" | "candidate_promote" | "candidate_build_run" | "build_run";

export function ManualActionEventsPage() {
  const query = new URLSearchParams(window.location.search);
  const [filters, setFilters] = useState({
    limit: 50,
    actor: query.get("actor") ?? "",
    action: (query.get("action") as ManualAction | null) ?? "",
    fromApproval: query.get("fromApproval") ?? query.get("from_approval") ?? "",
    candidateId: query.get("candidateId") ?? query.get("candidate_id") ?? "",
    buildId: query.get("buildId") ?? query.get("build_id") ?? "",
  });
  const [history, setHistory] = useState<KnowledgeBaseManualActionEventHistoryResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setIsLoading(true);
    setError(null);
    try {
      const response = await listKnowledgeBaseManualActionEvents({
        limit: filters.limit,
        actor: filters.actor || undefined,
        action: filters.action || undefined,
        from_approval: filters.fromApproval || undefined,
        candidate_id: filters.candidateId || undefined,
        build_id: filters.buildId || undefined,
      });
      setHistory(response);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not load manual action events.");
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // Initial query params should auto-load once.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <main className="app-shell audit-detail-page">
      <header className="top-bar">
        <div>
          <KbBreadcrumbs items={[{ label: "Analyzer", href: "/" }, { label: "Manual Events" }]} />
          <h1>Manual action events</h1>
          <p>Review confirmed manual promote/run actions by actor, action, approval, candidate, or build.</p>
        </div>
        <a className="secondary-button link-button" href="/">Back to Analyzer</a>
      </header>

      {error && (
        <section className="panel job-error">
          <h2>Error</h2>
          <p>{error}</p>
        </section>
      )}

      <section className="panel">
        <div className="panel-header">
          <h2>Filters</h2>
          <button className="primary-button" type="button" disabled={isLoading} onClick={load}>Load manual events</button>
        </div>
        <div className="form-grid">
          <label>
            Actor
            <input value={filters.actor} onChange={(event) => setFilters((current) => ({ ...current, actor: event.target.value }))} />
          </label>
          <label>
            Action
            <select value={filters.action} onChange={(event) => setFilters((current) => ({ ...current, action: event.target.value as ManualAction }))}>
              <option value="">all</option>
              <option value="candidate_promote">candidate_promote</option>
              <option value="candidate_build_run">candidate_build_run</option>
              <option value="build_run">build_run</option>
            </select>
          </label>
          <label>
            Limit
            <input min={1} max={200} type="number" value={filters.limit} onChange={(event) => setFilters((current) => ({ ...current, limit: Number(event.target.value) }))} />
          </label>
          <label>
            From approval
            <input value={filters.fromApproval} onChange={(event) => setFilters((current) => ({ ...current, fromApproval: event.target.value }))} />
          </label>
          <label>
            Candidate id
            <input value={filters.candidateId} onChange={(event) => setFilters((current) => ({ ...current, candidateId: event.target.value }))} />
          </label>
          <label>
            Build id
            <input value={filters.buildId} onChange={(event) => setFilters((current) => ({ ...current, buildId: event.target.value }))} />
          </label>
        </div>
      </section>

      {history && (
        <>
          <section className="panel">
            <div className="panel-header">
              <h2>Summary</h2>
              <span className="muted">{history.total_count} events</span>
            </div>
            <div className="metric-grid">
              <Metric label="Actors" value={formatDistribution(history.actor_counts)} />
              <Metric label="Actions" value={formatDistribution(history.action_counts)} />
              <Metric label="Loaded" value={String(history.events.length)} />
            </div>
          </section>

          <section className="panel wide-panel">
            <div className="panel-header">
              <h2>Events</h2>
            </div>
            {history.events.length === 0 ? (
              <p className="muted">No manual events match the current filters.</p>
            ) : (
              <div className="manual-event-table">
                <div className="table-heading">Created</div>
                <div className="table-heading">Actor</div>
                <div className="table-heading">Action</div>
                <div className="table-heading">Type</div>
                <div className="table-heading">Candidate</div>
                <div className="table-heading">Build</div>
                <div className="table-heading">Approval</div>
                <div className="table-heading">Message</div>
                {history.events.map((event) => <ManualEventRow event={event} key={event.id} />)}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  );
}

function ManualEventRow({ event }: { event: KnowledgeBaseEventRead }) {
  const metadata = eventMetadata(event);
  const actor = stringValue(metadata.actor);
  const action = stringValue(metadata.action);
  const candidateId = stringValue(metadata.candidate_id);
  const buildId = event.build_id || event.related_build_id || stringValue(metadata.build_id);
  const fromApproval = stringValue(metadata.from_approval);
  return (
    <div className="manual-event-row">
      <span>{formatDate(event.created_at)}</span>
      <span>{actor ? <a className="entity-link" href={`/kb/manual-events?actor=${encodeURIComponent(actor)}`}>{actor}</a> : "-"}</span>
      <span>{action || "-"}</span>
      <span>{event.event_type}</span>
      <span>{candidateId ? <a className="entity-link" href={kbCandidateHref(candidateId, fromApproval || null)}>{candidateId}</a> : "-"}</span>
      <span>{buildId ? <a className="entity-link" href={kbBuildHref(buildId, { fromApproval: fromApproval || null, fromCandidate: candidateId || null })}>{buildId}</a> : "-"}</span>
      <span>{fromApproval ? <a className="entity-link" href={kbAuditApprovalHref(fromApproval)}>{fromApproval}</a> : "-"}</span>
      <span>{event.message || "-"}</span>
    </div>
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

function eventMetadata(event: KnowledgeBaseEventRead): Record<string, unknown> {
  try {
    const value = JSON.parse(event.metadata_json) as unknown;
    return value && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : {};
  } catch {
    return {};
  }
}

function stringValue(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function formatDate(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("ru-RU");
}

function formatDistribution(values: Record<string, number>): string {
  const entries = Object.entries(values);
  return entries.length ? entries.map(([key, value]) => `${key}: ${value}`).join(", ") : "-";
}
