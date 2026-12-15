import type { DecisionAnalysis } from "../api/types";
import { formatNumber, formatSigned } from "../utils/format";
import { displayActionLabel, sourceLabels, verdictLabels } from "../utils/i18n";

interface ResultPanelProps {
  analysis: DecisionAnalysis | null;
  isLoading: boolean;
  error: string | null;
}

export function ResultPanel({ analysis, isLoading, error }: ResultPanelProps) {
  if (isLoading) {
    return (
      <section className="panel result-panel">
        <h2>Анализ</h2>
        <p className="muted">Анализируем ситуацию...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section className="panel result-panel error-panel">
        <h2>Ошибка анализа</h2>
        <pre>{error}</pre>
      </section>
    );
  }

  if (!analysis) {
    return (
      <section className="panel result-panel">
        <h2>Анализ</h2>
        <p className="muted">Заполните ситуацию и нажмите «Анализировать».</p>
      </section>
    );
  }

  const { recommended_action: recommended, metrics } = analysis;
  const metadata = analysis.metadata ?? {};
  const hasExplicitEvMetadata = "has_real_ev" in metadata || "has_approx_ev" in metadata;
  const hasRealEv = metadata.has_real_ev === true || (!hasExplicitEvMetadata && analysis.source !== "solver");
  const hasApproxEv = metadata.has_approx_ev === true;
  const hasEv = hasRealEv || hasApproxEv;
  const hasRealFrequencies = metadata.has_real_frequencies === true;
  const solverName = typeof metadata.solver_name === "string" ? metadata.solver_name : null;
  const evBadge = hasRealEv ? "EV солвера" : hasApproxEv ? "EV приближенно" : "EV недоступен";
  const qualityStatus = typeof metadata.quality_status === "string" ? metadata.quality_status : null;
  const qualityChecks = Array.isArray(metadata.quality_checks) ? metadata.quality_checks : [];

  return (
    <section className="result-stack">
      <div className="panel recommendation-panel">
        <div>
          <div className="badge-row">
            <span className="source-badge">{solverName ?? sourceLabels[analysis.source] ?? analysis.source}</span>
            {hasRealFrequencies && <span className="source-badge real-badge">Частоты GTO</span>}
            <span className={`source-badge ${hasEv ? "real-badge" : "muted-badge"}`}>{evBadge}</span>
          </div>
          <h2>{displayActionLabel(recommended.label)}</h2>
          <p className="muted">Рекомендованное действие</p>
        </div>
        <div className="recommendation-stats">
          <span>{hasEv ? `${formatSigned(recommended.ev_bb, "bb")} EV` : "EV: -"}</span>
          <span>{hasEv ? `${formatSigned(recommended.profitability_percent, "%")} плюсовость` : "Плюсовость: -"}</span>
          <span>{formatNumber(recommended.frequency_percent)}% частота</span>
          <span>{formatNumber(analysis.confidence * 100, 0)}% уверенность</span>
        </div>
      </div>

      <div className="panel metrics-panel">
        <h2>Метрики</h2>
        <div className="metrics-grid">
          <Metric label="Эффективный стек" value={formatNumber(metrics.effective_stack)} />
          <Metric label="Стек героя" value={`${formatNumber(metrics.hero_stack_bb)}bb`} />
          <Metric label="Банк" value={`${formatNumber(metrics.pot_bb)}bb`} />
          <Metric label="SPR" value={formatNumber(metrics.spr)} />
          <Metric label="Доколлить" value={formatNumber(metrics.amount_to_call)} />
          <Metric label="Шансы банка" value={metrics.pot_odds === null ? "N/A" : `${formatNumber(metrics.pot_odds * 100)}%`} />
          <Metric label="Мин. рейз" value={formatNumber(metrics.min_raise)} />
        </div>
      </div>

      <div className="panel wide-panel">
        <h2>Действия</h2>
        <div className="evaluation-table">
          <div className="table-heading">Действие</div>
          <div className="table-heading">Сумма</div>
          <div className="table-heading">EV</div>
          <div className="table-heading">Плюсовость</div>
          <div className="table-heading">Частота</div>
          <div className="table-heading">Оценка</div>
          {analysis.action_evaluations.map((action) => (
            <div className={`evaluation-row verdict-${action.verdict}`} key={`${action.action_type}-${action.amount}`}>
              <strong>{displayActionLabel(action.label)}</strong>
              <span>{formatNumber(action.amount)}</span>
              <span>{hasEv ? formatSigned(action.ev_bb, "bb") : "-"}</span>
              <span>{hasEv ? formatSigned(action.profitability_percent, "%") : "-"}</span>
              <span>{formatNumber(action.frequency_percent)}%</span>
              <span>{verdictLabels[action.verdict]}</span>
            </div>
          ))}
        </div>
      </div>

      {qualityStatus && (
        <div className="panel quality-panel">
          <div className="panel-header">
            <h2>Качество ответа</h2>
            <span className={`quality-badge quality-${qualityStatus}`}>{qualityLabel(qualityStatus)}</span>
          </div>
          <div className="quality-grid">
            {qualityChecks.map((item, index) => {
              const check = normalizeQualityCheck(item);
              return (
                <div className={`quality-check check-${check.status}`} key={`${check.name}-${index}`}>
                  <strong>{qualityCheckLabel(check.name)}</strong>
                  <span>{check.message}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      <div className="panel">
        <h2>Объяснение</h2>
        <p>{analysis.explanation}</p>
      </div>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function normalizeQualityCheck(item: unknown): { name: string; status: string; message: string } {
  if (!item || typeof item !== "object") {
    return { name: "unknown", status: "warning", message: String(item) };
  }
  const record = item as Record<string, unknown>;
  return {
    name: typeof record.name === "string" ? record.name : "unknown",
    status: typeof record.status === "string" ? record.status : "warning",
    message: typeof record.message === "string" ? record.message : "",
  };
}

function qualityLabel(status: string): string {
  const labels: Record<string, string> = {
    validated: "Проверено",
    warning: "Есть предупреждения",
    failed: "Ошибка качества",
    unsupported: "Вне scope",
  };
  return labels[status] ?? status;
}

function qualityCheckLabel(name: string): string {
  const labels: Record<string, string> = {
    scope_supported: "Scope",
    actions_exist: "Действия",
    frequency_sum: "Сумма частот",
    finite_frequencies: "Частоты",
    ev_present: "EV",
    finite_ev: "EV значения",
    recommended_action: "Рекомендация",
    ev_sanity: "Диапазон EV",
    high_frequency_ev_alignment: "Частота vs EV",
    mixed_action_ev_gap: "Микс EV",
  };
  return labels[name] ?? name;
}
