import { useState } from "react";

import type { DrillRecommendationItem, DrillRecommendationRequest, DrillRecommendationResponse, SolutionDetailResponse } from "../api/types";

const MARK_TYPES = ["mistake", "hard", "review", "favorite"] as const;
const STREETS = ["flop", "turn", "river"] as const;
const PERIODS: Array<{ value: NonNullable<DrillRecommendationRequest["period"]>; label: string }> = [
  { value: "today", label: "Сегодня" },
  { value: "7d", label: "7 дней" },
  { value: "30d", label: "30 дней" },
  { value: "all", label: "Все время" },
  { value: "custom", label: "Свой период" },
];

interface DrillRecommendationsPanelProps {
  result: DrillRecommendationResponse | null;
  message: string | null;
  isBusy: boolean;
  onLoad: (payload: DrillRecommendationRequest) => void;
  onStartSession: (payload: DrillRecommendationRequest) => void;
  onOpenDetail: (detail: SolutionDetailResponse) => void;
}

export function DrillRecommendationsPanel({ result, message, isBusy, onLoad, onStartSession, onOpenDetail }: DrillRecommendationsPanelProps) {
  const [filters, setFilters] = useState<DrillRecommendationRequest>({
    period: "30d",
    date_from: null,
    date_to: null,
    mark_types: ["mistake", "hard", "review"],
    streets: [],
    action_lines: [],
    range_profiles: [],
    include_done: false,
    limit: 20,
  });

  function toggleMarkType(markType: DrillRecommendationRequest["mark_types"][number]) {
    setFilters((current) => {
      const exists = current.mark_types.includes(markType);
      return { ...current, mark_types: exists ? current.mark_types.filter((item) => item !== markType) : [...current.mark_types, markType] };
    });
  }

  function toggleStreet(street: DrillRecommendationRequest["streets"][number]) {
    setFilters((current) => {
      const exists = current.streets.includes(street);
      return { ...current, streets: exists ? current.streets.filter((item) => item !== street) : [...current.streets, street] };
    });
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Drill-рекомендации</h2>
        <div className="button-row">
          <button className="secondary-button" type="button" disabled={isBusy || filters.mark_types.length === 0} onClick={() => onLoad(filters)}>
            {isBusy ? "Собираем..." : "Подобрать drill"}
          </button>
          <button className="secondary-button" type="button" disabled={isBusy || filters.mark_types.length === 0} onClick={() => onStartSession(filters)}>
            Начать сессию
          </button>
        </div>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="form-grid">
        <label>
          Период
          <select value={filters.period ?? "30d"} onChange={(event) => setFilters((current) => ({ ...current, period: event.target.value as NonNullable<DrillRecommendationRequest["period"]> }))}>
            {PERIODS.map((period) => <option key={period.value} value={period.value}>{period.label}</option>)}
          </select>
        </label>
        <label>
          Лимит
          <input type="number" min="1" max="100" value={filters.limit} onChange={(event) => setFilters((current) => ({ ...current, limit: Number(event.target.value) || 20 }))} />
        </label>
        <label className="check-row">
          <input type="checkbox" checked={filters.include_done} onChange={() => setFilters((current) => ({ ...current, include_done: !current.include_done }))} />
          Включать done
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
      <ToggleGroup title="Улицы" values={STREETS} selected={filters.streets} onToggle={toggleStreet} />
      {!result && <p className="muted">Загрузите рекомендации, чтобы получить короткую тренировочную сессию из самых важных спотов.</p>}
      {result && (
        <div className="preview-block">
          <div className="metric-grid">
            <Metric label="Найдено" value={String(result.total_count)} />
            <Metric label="В сессии" value={String(result.items.length)} />
            <Metric label="Период" value={result.period_label} />
          </div>
          <ReasonSummary values={result.reason_summary} />
          <div className="library-list">
            <strong>Очередь drill</strong>
            {result.items.map((item) => <RecommendationRow key={`${item.mark_id}-${item.spot_id}`} item={item} onOpenDetail={onOpenDetail} />)}
            {result.items.length === 0 && <p className="muted">Нет подходящих спотов для drill.</p>}
          </div>
        </div>
      )}
    </section>
  );
}

function RecommendationRow({ item, onOpenDetail }: { item: DrillRecommendationItem; onOpenDetail: (detail: SolutionDetailResponse) => void }) {
  return (
    <div className="library-item preview-item">
      <strong>{item.detail.situation.board_cards.join(" ")} / {item.detail.situation.hero_cards.join(" ")}</strong>
      <span>score: {item.priority_score.toFixed(0)} / {item.mark_type} / {item.status}</span>
      <span>{item.street} / {item.action_line}</span>
      <span>{item.range_profile}</span>
      <span>{item.reason}</span>
      <span>{item.due_now ? "due now" : `reviews: ${item.review_count}`}</span>
      <button className="secondary-button" type="button" onClick={() => onOpenDetail(item.detail)}>Открыть detail</button>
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

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ReasonSummary({ values }: { values: Record<string, number> }) {
  const entries = Object.entries(values).sort((a, b) => b[1] - a[1]).slice(0, 8);
  if (entries.length === 0) return null;
  return (
    <div className="library-list">
      <strong>Почему эти споты</strong>
      {entries.map(([key, value]) => (
        <div className="library-item preview-item" key={key}>
          <span>{key}</span>
          <strong>{String(value)}</strong>
        </div>
      ))}
    </div>
  );
}
