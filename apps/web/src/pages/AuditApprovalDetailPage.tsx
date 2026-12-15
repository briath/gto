import { useEffect, useMemo, useState } from "react";

import { ApiError, getKnowledgeBaseBranchCandidatePlanQueueAuditApprovalDetail } from "../api/client";
import type { KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse, KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem, KnowledgeBaseEventRead } from "../api/types";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";
import { kbAuditApprovalHref, kbBuildHref, kbCandidateHref, shortKbId } from "../utils/kbLinks";

type DiffFilter = "all" | "changed" | KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem["change_type"];

const DIFF_FILTERS: Array<{ value: DiffFilter; label: string }> = [
  { value: "all", label: "Все" },
  { value: "changed", label: "Только изменения" },
  { value: "added", label: "Добавлены" },
  { value: "removed", label: "Удалены" },
  { value: "readiness_changed", label: "Readiness" },
  { value: "updated", label: "Обновлены" },
  { value: "build_changed", label: "Build" },
  { value: "unchanged", label: "Без изменений" },
];

export function AuditApprovalDetailPage({ token }: { token: string }) {
  const [detail, setDetail] = useState<KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse | null>(null);
  const [filter, setFilter] = useState<DiffFilter>("changed");
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isActive = true;
    setIsLoading(true);
    setError(null);
    getKnowledgeBaseBranchCandidatePlanQueueAuditApprovalDetail(token)
      .then((response) => {
        if (!isActive) return;
        setDetail(response);
      })
      .catch((exc: unknown) => {
        if (!isActive) return;
        if (exc instanceof ApiError && exc.status === 404) {
          setError("Audit approval не найден. Проверь token или открой запись из истории approvals.");
        } else if (exc instanceof Error) {
          setError(exc.message);
        } else {
          setError("Не удалось загрузить audit approval detail.");
        }
      })
      .finally(() => {
        if (isActive) setIsLoading(false);
      });
    return () => {
      isActive = false;
    };
  }, [token]);

  const usability = useMemo(() => (detail ? getUsability(detail) : null), [detail]);
  const filteredDiff = useMemo(() => {
    if (!detail) return [];
    if (filter === "all") return detail.queue_diff;
    if (filter === "changed") return detail.queue_diff.filter((item) => item.change_type !== "unchanged");
    return detail.queue_diff.filter((item) => item.change_type === filter);
  }, [detail, filter]);
  const events = useMemo(() => mergeEvents(detail), [detail]);

  return (
    <main className="app-shell audit-detail-page">
      <header className="top-bar">
        <div>
          <KbBreadcrumbs
            items={[
              { label: "Analyzer", href: "/" },
              { label: "Approval", href: kbAuditApprovalHref(token) },
              { label: token, title: token, shorten: true },
            ]}
          />
          <h1>Audit approval detail</h1>
          <p>Расследование approval token, очереди кандидатов и связанных bulk events.</p>
        </div>
        <a className="secondary-button link-button" href="/">
          Назад к анализатору
        </a>
      </header>

      {isLoading && (
        <section className="panel">
          <p className="muted">Загружаю approval detail...</p>
        </section>
      )}

      {error && (
        <section className="panel job-error">
          <h2>Не удалось открыть approval</h2>
          <p>{error}</p>
        </section>
      )}

      {detail && usability && (
        <>
          <section className={`panel recommendation-panel audit-usable-${usability.canUse ? "yes" : "no"}`}>
            <div>
              <span className={`source-badge ${usability.canUse ? "real-badge" : "muted-badge"}`}>
                {usability.canUse ? "Можно использовать" : "Нужна проверка"}
              </span>
              <h2>{usability.title}</h2>
              <p className="muted">{usability.reason}</p>
            </div>
            <div className="recommendation-stats">
              <span>Queue changed: {detail.queue_changed ? "yes" : "no"}</span>
              <span>Events: {detail.related_events.length}</span>
              <span>Bulk events: {detail.bulk_events.length}</span>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Summary</h2>
              <span className="muted">{detail.approval.token}</span>
            </div>
            <div className="metric-grid">
              <Metric label="Status" value={detail.approval.status} />
              <Metric label="Action" value={detail.approval.intended_action} />
              <Metric label="Config" value={detail.approval.config_id} />
              <Metric label="Active" value={String(detail.approval.is_active)} />
              <Metric label="Used" value={String(detail.approval.is_used)} />
              <Metric label="Expired" value={String(detail.approval.is_expired)} />
              <Metric label="Limit" value={String(detail.approval.limit)} />
              <Metric label="Include promoted" value={String(detail.approval.include_promoted)} />
              <Metric label="Include rejected" value={String(detail.approval.include_rejected)} />
              <Metric label="Created" value={formatDate(detail.approval.created_at)} />
              <Metric label="Expires" value={formatDate(detail.approval.expires_at)} />
              <Metric label="Used at" value={formatDate(detail.approval.used_at)} />
              <Metric label="Audit fingerprint" value={shortHash(detail.approval.queue_fingerprint)} />
              <Metric label="Current fingerprint" value={shortHash(detail.current_queue_fingerprint)} />
              <Metric label="Checks" value={formatDistribution(detail.approval.check_statuses)} />
            </div>
          </section>

          <section className="panel wide-panel">
            <div className="panel-header">
              <h2>Queue Diff</h2>
              <div className="range-tabs audit-filter-tabs">
                {DIFF_FILTERS.map((item) => (
                  <button className={filter === item.value ? "active-tab" : ""} type="button" key={item.value} onClick={() => setFilter(item.value)}>
                    {item.label}
                  </button>
                ))}
              </div>
            </div>
            {filteredDiff.length === 0 ? (
              <p className="muted">Для выбранного фильтра diff пуст.</p>
            ) : (
              <div className="audit-diff-table">
                <div className="table-heading">Candidate</div>
                <div className="table-heading">Change</div>
                <div className="table-heading">Before readiness</div>
                <div className="table-heading">After readiness</div>
                <div className="table-heading">Before preset</div>
                <div className="table-heading">After preset</div>
                <div className="table-heading">Before build</div>
                <div className="table-heading">After build</div>
                <div className="table-heading">Message</div>
                {filteredDiff.map((item) => (
                  <DiffRow item={item} fromApproval={detail.approval.token} key={`${item.candidate_id}-${item.change_type}`} />
                ))}
              </div>
            )}
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Candidates and Builds</h2>
            </div>
            <div className="cards-grid">
              <ListCard title={`Candidates (${detail.candidate_ids.length})`} values={detail.candidate_ids} kind="candidate" fromApproval={detail.approval.token} />
              <ListCard title={`Builds (${detail.build_ids.length})`} values={detail.build_ids} kind="build" fromApproval={detail.approval.token} />
            </div>
          </section>

          <section className="panel wide-panel">
            <div className="panel-header">
              <h2>Event Timeline</h2>
              <div className="button-row">
                <a className="secondary-button link-button" href={`/kb/manual-events?fromApproval=${encodeURIComponent(detail.approval.token)}`}>
                  Review manual events
                </a>
                <span className="muted">{events.length} events</span>
              </div>
            </div>
            {events.length === 0 ? (
              <p className="muted">Связанных событий пока нет.</p>
            ) : (
              <div className="audit-event-table">
                <div className="table-heading">Created</div>
                <div className="table-heading">Type</div>
                <div className="table-heading">Status</div>
                <div className="table-heading">Actor</div>
                <div className="table-heading">Build</div>
                <div className="table-heading">Related build</div>
                <div className="table-heading">Message</div>
                {events.map((event) => (
                  <EventRow event={event} fromApproval={detail.approval.token} key={`${event.id}-${event.event_type}`} />
                ))}
              </div>
            )}
          </section>

          {detail.messages.length > 0 && (
            <section className="panel">
              <div className="panel-header">
                <h2>Messages</h2>
              </div>
              <div className="library-list">
                {detail.messages.map((message) => (
                  <div className="library-item preview-item" key={message}>
                    <strong>{message}</strong>
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </main>
  );
}

function getUsability(detail: KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse): { canUse: boolean; title: string; reason: string } {
  const approval = detail.approval;
  if (approval.is_used) {
    return { canUse: false, title: "Approval уже использован", reason: "Dangerous bulk action требует одноразовый approval token." };
  }
  if (approval.is_expired) {
    return { canUse: false, title: "Approval истёк", reason: "Запусти новый audit, чтобы получить свежий token." };
  }
  if (!approval.is_active) {
    return { canUse: false, title: "Approval не активен", reason: "Token нельзя использовать для bulk action в текущем состоянии." };
  }
  if (approval.status === "blocked") {
    return { canUse: false, title: "Audit заблокирован", reason: "Очередь не прошла проверки безопасности для bulk action." };
  }
  if (detail.queue_changed) {
    return { canUse: false, title: "Очередь изменилась после audit", reason: "Fingerprint не совпадает. Запусти audit заново перед bulk action." };
  }
  return { canUse: true, title: "Approval актуален", reason: "Token активен, audit не заблокирован, очередь совпадает с одобренным snapshot." };
}

function mergeEvents(detail: KnowledgeBaseCandidatePlanQueueAuditApprovalDetailResponse | null): KnowledgeBaseEventRead[] {
  if (!detail) return [];
  const byId = new Map<number, KnowledgeBaseEventRead>();
  for (const event of [...detail.related_events, ...detail.bulk_events]) {
    byId.set(event.id, event);
  }
  return Array.from(byId.values()).sort((a, b) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime());
}

function DiffRow({ item, fromApproval }: { item: KnowledgeBaseCandidatePlanQueueAuditApprovalDiffItem; fromApproval: string }) {
  const beforeBuild = valueFrom(item.before, "promoted_build_id");
  const afterBuild = valueFrom(item.after, "promoted_build_id");
  return (
    <div className={`audit-diff-row diff-${item.change_type}`}>
      <span>
        <EntityLink kind="candidate" value={item.candidate_id} fromApproval={fromApproval} />
      </span>
      <span>{item.change_type}</span>
      <span>{valueFrom(item.before, "readiness")}</span>
      <span>{valueFrom(item.after, "readiness")}</span>
      <span>{valueFrom(item.before, "promotion_preset_id")}</span>
      <span>{valueFrom(item.after, "promotion_preset_id")}</span>
      <span><EntityLink kind="build" value={beforeBuild} fromApproval={fromApproval} /></span>
      <span><EntityLink kind="build" value={afterBuild} fromApproval={fromApproval} /></span>
      <span>{item.message}</span>
    </div>
  );
}

function EventRow({ event, fromApproval }: { event: KnowledgeBaseEventRead; fromApproval: string }) {
  const metadata = eventMetadata(event);
  const actor = typeof metadata.actor === "string" ? metadata.actor : "-";
  return (
    <div className="audit-event-row">
      <span>{formatDate(event.created_at)}</span>
      <span>{event.event_type}</span>
      <span>{event.status}</span>
      <span>{actor !== "-" ? <a className="entity-link" href={`/kb/manual-events?actor=${encodeURIComponent(actor)}`}>{actor}</a> : "-"}</span>
      <span><EntityLink kind="build" value={event.build_id || "-"} fromApproval={fromApproval} /></span>
      <span><EntityLink kind="build" value={event.related_build_id || "-"} fromApproval={fromApproval} /></span>
      <span>{event.message || "-"}</span>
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

function ListCard({ title, values, kind, fromApproval }: { title: string; values: string[]; kind: "candidate" | "build"; fromApproval: string }) {
  return (
    <div className="library-item preview-item">
      <strong>{title}</strong>
      {values.length === 0 ? <span>-</span> : values.map((value) => <span key={value}><EntityLink kind={kind} value={value} fromApproval={fromApproval} /></span>)}
    </div>
  );
}

function EntityLink({ kind, value, fromApproval }: { kind: "candidate" | "build"; value: string; fromApproval: string }) {
  if (!value || value === "-") return <>{value || "-"}</>;
  const path = kind === "candidate" ? kbCandidateHref(value, fromApproval) : kbBuildHref(value, { fromApproval });
  return <a className="entity-link" href={path} title={value}>{shortKbId(value)}</a>;
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value || "-"}</strong>
    </div>
  );
}

function valueFrom(source: Record<string, unknown>, key: string): string {
  const value = source[key];
  if (value === null || value === undefined || value === "") return "-";
  if (Array.isArray(value)) return value.join(", ") || "-";
  return String(value);
}

function shortHash(value?: string | null): string {
  return value ? value.slice(0, 12) : "-";
}

function formatDate(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("ru-RU");
}

function formatDistribution(values: Record<string, unknown>): string {
  const entries = Object.entries(values);
  if (entries.length === 0) return "-";
  return entries.map(([key, value]) => `${key}: ${String(value)}`).join(", ");
}
