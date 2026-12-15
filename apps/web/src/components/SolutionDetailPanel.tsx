import { useState } from "react";

import type { ActionDelta, ActionEvaluation, SolutionCompareResponse, SolutionDetailResponse, SolverConfigRead, StudyMarkRead } from "../api/types";

interface SolutionDetailPanelProps {
  detail: SolutionDetailResponse | null;
  configs: SolverConfigRead[];
  comparison: SolutionCompareResponse | null;
  marks: StudyMarkRead[];
  message: string | null;
  isLoading: boolean;
  isBusy: boolean;
  onCompare: (compareConfigId: string) => void;
  onCreateMark: (markType: "review" | "hard" | "mistake" | "favorite", note: string) => void;
  onDeleteMark: (markId: number) => void;
}

export function SolutionDetailPanel({ detail, configs, comparison, marks, message, isLoading, isBusy, onCompare, onCreateMark, onDeleteMark }: SolutionDetailPanelProps) {
  const [compareConfigId, setCompareConfigId] = useState("");
  const [note, setNote] = useState("");
  const comparableConfigs = detail ? configs.filter((config) => config.config_id !== detail.config.config_id) : [];
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Детали решения</h2>
        {isLoading && <span className="muted">Загружаем...</span>}
      </div>
      {message && <p className="muted">{message}</p>}
      {!detail && !isLoading && <p className="muted">Откройте node из поиска по базе решений.</p>}
      {detail && (
        <div className="preview-block">
          <div className="library-list">
            <div className="library-item preview-item">
              <strong>{detail.situation.board_cards.join(" ")} / {detail.situation.hero_cards.join(" ")}</strong>
              <span>{detail.spot.position_family}, {detail.spot.street}, {detail.status}</span>
              <span>{detail.node_path ?? "node: -"}</span>
              <span>{detail.range_profile_name ?? detail.range_profile ?? "range: -"}</span>
              <span>{detail.pack_context?.pack_name ?? "pack: -"}</span>
            </div>
          </div>

          <div className="metric-grid">
            <Metric label="Рекомендация" value={detail.recommended_action?.label ?? "-"} />
            <Metric label="EV" value={formatNumber(detail.recommended_action?.ev_bb)} />
            <Metric label="Частота" value={`${formatNumber(detail.recommended_action?.frequency_percent)}%`} />
            <Metric label="Quality" value={detail.quality_status ?? "-"} />
            <Metric label="EV source" value={detail.ev_source ?? "-"} />
            <Metric label="Run dir" value={detail.run_dir ?? "-"} />
          </div>

          <ActionTable actions={detail.action_evaluations} />

          <div className="form-grid">
            <label>
              Compare config
              <select value={compareConfigId} onChange={(event) => setCompareConfigId(event.target.value)}>
                <option value="">Выбрать...</option>
                {comparableConfigs.map((config) => <option key={config.config_id} value={config.config_id}>{config.name}</option>)}
              </select>
            </label>
            <label>
              Study note
              <input value={note} onChange={(event) => setNote(event.target.value)} />
            </label>
          </div>
          <div className="button-row">
            <button className="secondary-button" type="button" disabled={!compareConfigId || isBusy} onClick={() => onCompare(compareConfigId)}>
              Сравнить
            </button>
            {(["review", "hard", "mistake", "favorite"] as const).map((markType) => (
              <button key={markType} className="secondary-button" type="button" disabled={isBusy} onClick={() => onCreateMark(markType, note)}>
                {markType}
              </button>
            ))}
          </div>

          {comparison && <ComparisonView comparison={comparison} />}

          {marks.length > 0 && (
            <div className="library-list">
              {marks.map((mark) => (
                <div className="library-item preview-item" key={mark.id}>
                  <strong>{mark.mark_type}</strong>
                  <span>{mark.note ?? "note: -"}</span>
                  <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onDeleteMark(mark.id)}>
                    Удалить
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="metric-grid">
            <Metric label="Solver config" value={detail.config.name} />
            <Metric label="Accuracy" value={String(detail.settings.accuracy)} />
            <Metric label="Iterations" value={String(detail.settings.max_iteration)} />
            <Metric label="Threads" value={String(detail.settings.threads)} />
            <Metric label="Bet sizes" value={detail.settings.bet_sizes.join(", ")} />
            <Metric label="Raise sizes" value={detail.settings.raise_sizes.join(", ")} />
          </div>
        </div>
      )}
    </section>
  );
}

function ComparisonView({ comparison }: { comparison: SolutionCompareResponse }) {
  return (
    <div className="preview-block">
      <strong>{comparison.summary}</strong>
      <div className="library-list">
        {comparison.deltas.map((delta) => <DeltaRow key={delta.action_key} delta={delta} />)}
        {comparison.deltas.length === 0 && <p className="muted">Нет actions для сравнения.</p>}
      </div>
    </div>
  );
}

function DeltaRow({ delta }: { delta: ActionDelta }) {
  return (
    <div className="library-item preview-item">
      <strong>{delta.label}</strong>
      <span>Base EV/Freq: {formatNumber(delta.base_ev_bb)} / {formatNumber(delta.base_frequency_percent)}%</span>
      <span>Compare EV/Freq: {formatNumber(delta.compare_ev_bb)} / {formatNumber(delta.compare_frequency_percent)}%</span>
      <span>Delta: {formatSigned(delta.delta_ev_bb)}bb / {formatSigned(delta.delta_frequency_percent)}%</span>
    </div>
  );
}

function ActionTable({ actions }: { actions: ActionEvaluation[] }) {
  if (actions.length === 0) {
    return <p className="muted">Для этого node пока нет action evaluations.</p>;
  }
  return (
    <div className="library-list">
      {actions.map((action) => (
        <div className="library-item preview-item" key={`${action.action_type}-${action.amount}-${action.label}`}>
          <strong>{action.label}</strong>
          <span>EV: {formatNumber(action.ev_bb)}bb</span>
          <span>Freq: {formatNumber(action.frequency_percent)}%</span>
          <span>Profit: {formatNumber(action.profitability_percent)}%</span>
          <span>{action.verdict}</span>
        </div>
      ))}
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

function formatNumber(value?: number | null) {
  return typeof value === "number" ? value.toFixed(2) : "-";
}

function formatSigned(value?: number | null) {
  return typeof value === "number" ? `${value >= 0 ? "+" : ""}${value.toFixed(2)}` : "-";
}
