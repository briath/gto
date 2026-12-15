import { useState } from "react";

import type { LeakBreakdownItem, ReviewQueueItem, StudyProgressRequest, StudyProgressResponse, SolutionDetailResponse } from "../api/types";

const MARK_TYPES = ["review", "hard", "mistake", "favorite"] as const;
const STATUSES = ["open", "done", "snoozed", "archived"] as const;
const PERIODS: Array<{ value: NonNullable<StudyProgressRequest["period"]>; label: string }> = [
  { value: "all", label: "Все время" },
  { value: "today", label: "Сегодня" },
  { value: "7d", label: "7 дней" },
  { value: "30d", label: "30 дней" },
  { value: "custom", label: "Свой период" },
];

interface StudyProgressPanelProps {
  progress: StudyProgressResponse | null;
  message: string | null;
  isBusy: boolean;
  onLoad: (payload: StudyProgressRequest) => void;
  onOpenDetail: (detail: SolutionDetailResponse) => void;
}

export function StudyProgressPanel({ progress, message, isBusy, onLoad, onOpenDetail }: StudyProgressPanelProps) {
  const [filters, setFilters] = useState<StudyProgressRequest>({
    period: "30d",
    date_from: null,
    date_to: null,
    mark_types: ["review", "hard", "mistake", "favorite"],
    statuses: [],
  });

  function toggleMarkType(markType: StudyProgressRequest["mark_types"][number]) {
    setFilters((current) => {
      const exists = current.mark_types.includes(markType);
      return { ...current, mark_types: exists ? current.mark_types.filter((item) => item !== markType) : [...current.mark_types, markType] };
    });
  }

  function toggleStatus(status: StudyProgressRequest["statuses"][number]) {
    setFilters((current) => {
      const exists = current.statuses.includes(status);
      return { ...current, statuses: exists ? current.statuses.filter((item) => item !== status) : [...current.statuses, status] };
    });
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Прогресс обучения</h2>
        <button className="secondary-button" type="button" disabled={isBusy || filters.mark_types.length === 0} onClick={() => onLoad(filters)}>
          {isBusy ? "Обновляем..." : "Обновить"}
        </button>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="form-grid">
        <label>
          Период
          <select value={filters.period ?? "all"} onChange={(event) => setFilters((current) => ({ ...current, period: event.target.value as NonNullable<StudyProgressRequest["period"]> }))}>
            {PERIODS.map((period) => <option key={period.value} value={period.value}>{period.label}</option>)}
          </select>
        </label>
        <label>
          От
          <input type="date" value={filters.date_from ?? ""} disabled={filters.period !== "custom"} onChange={(event) => setFilters((current) => ({ ...current, date_from: event.target.value || null }))} />
        </label>
        <label>
          До
          <input type="date" value={filters.date_to ?? ""} disabled={filters.period !== "custom"} onChange={(event) => setFilters((current) => ({ ...current, date_to: event.target.value || null }))} />
        </label>
      </div>
      <ToggleGroup title="Типы отметок" values={MARK_TYPES} selected={filters.mark_types} onToggle={toggleMarkType} />
      <ToggleGroup title="Статусы" values={STATUSES} selected={filters.statuses} onToggle={toggleStatus} />
      {!progress && <p className="muted">Обновите dashboard, чтобы увидеть прогресс обучения, повторения и проблемные группы.</p>}
      {progress && (
        <div className="preview-block">
          <strong>Период: {progress.period_label}</strong>
          <div className="metric-grid">
            <Metric label="Всего отметок" value={String(progress.total_marks)} />
            <Metric label="Открытые" value={String(progress.open_count)} />
            <Metric label="Due now" value={String(progress.due_count)} />
            <Metric label="Повторено" value={String(progress.reviewed_in_period)} />
            <Metric label="Again rate" value={formatPercent(progress.again_rate)} />
            <Metric label="Hard/mistake" value={formatPercent(progress.hard_mistake_share)} />
            <Metric label="Due/open" value={formatPercent(progress.due_open_ratio)} />
            <Metric label="Done actions" value={String(progress.done_action_count)} />
            <Metric label="Again/Later" value={`${progress.again_count}/${progress.later_count}`} />
            <Metric label="Архив" value={String(progress.archive_action_count)} />
            <Metric label="Done marks" value={String(progress.done_count)} />
            <Metric label="Avg reviews" value={progress.average_review_count.toFixed(2)} />
          </div>
          <LeakBreakdown items={progress.leak_breakdown} />
          <Distribution title="Типы отметок" values={progress.mark_type_distribution} />
          <Distribution title="Статусы" values={progress.status_distribution} />
          <Distribution title="Улицы" values={progress.street_distribution} />
          <Distribution title="Линии" values={progress.action_line_distribution} />
          <Distribution title="Range profiles" values={progress.range_profile_distribution} />
          <Distribution title="Повторения по дням" values={progress.daily_review_counts} />
          <TopDue items={progress.top_due_items} onOpenDetail={onOpenDetail} />
        </div>
      )}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ToggleGroup<T extends string>({ title, values, selected, onToggle }: { title: string; values: readonly T[]; selected: T[]; onToggle: (value: T) => void }) {
  return (
    <div className="toggle-block">
      <strong>{title}</strong>
      <div className="toggle-grid">
        {values.map((value) => (
          <label key={value} className="check-row">
            <input type="checkbox" checked={selected.includes(value)} onChange={() => onToggle(value)} />
            {value}
          </label>
        ))}
      </div>
    </div>
  );
}

function Distribution({ title, values }: { title: string; values: Record<string, number> }) {
  const entries = Object.entries(values).sort((a, b) => b[1] - a[1]).slice(0, 8);
  if (entries.length === 0) return null;
  return (
    <div className="library-list">
      <strong>{title}</strong>
      {entries.map(([key, value]) => (
        <div className="library-item preview-item" key={key}>
          <span>{key}</span>
          <strong>{String(value)}</strong>
        </div>
      ))}
    </div>
  );
}

function LeakBreakdown({ items }: { items: LeakBreakdownItem[] }) {
  if (items.length === 0) return <p className="muted">Пока нет данных для breakdown по утечкам.</p>;
  return (
    <div className="library-list">
      <strong>Проблемные группы</strong>
      {items.map((item) => (
        <div className="library-item preview-item" key={item.key}>
          <strong>{item.label}</strong>
          <span>marks: {item.total_marks}, open: {item.open_count}, due: {item.due_count}</span>
          <span>mistake/hard: {item.mistake_count}/{item.hard_count}</span>
          <span>reviewed: {item.reviewed_count}, avg: {item.average_review_count.toFixed(2)}</span>
        </div>
      ))}
    </div>
  );
}

function TopDue({ items, onOpenDetail }: { items: ReviewQueueItem[]; onOpenDetail: (detail: SolutionDetailResponse) => void }) {
  if (items.length === 0) return <p className="muted">Нет due items.</p>;
  return (
    <div className="library-list">
      <strong>Top due</strong>
      {items.map((item) => (
        <div className="library-item preview-item" key={item.mark.id}>
          <strong>{item.detail.situation.board_cards.join(" ")} / {item.detail.situation.hero_cards.join(" ")}</strong>
          <span>{item.mark.mark_type}, reviews: {item.mark.review_count}</span>
          <span>{item.detail.node_path ?? "node: -"}</span>
          <button className="secondary-button" type="button" onClick={() => onOpenDetail(item.detail)}>Открыть detail</button>
        </div>
      ))}
    </div>
  );
}

function formatPercent(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}
