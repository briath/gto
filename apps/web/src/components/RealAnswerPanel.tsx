import type { ActionEvaluation, KnowledgeBaseBranchMatchPreviewResponse, KnowledgeBaseSpotRouteAction, KnowledgeBaseSpotRouteDecisionResponse, RealAnswerResponse, RecommendationAction } from "../api/types";

interface RealAnswerPanelProps {
  answer: RealAnswerResponse | null;
  branchPreview: KnowledgeBaseBranchMatchPreviewResponse | null;
  spotRouteDecision: KnowledgeBaseSpotRouteDecisionResponse | null;
  message: string | null;
  isBusy: boolean;
  autoQueue: boolean;
  allowFallback: boolean;
  allowSimilar: boolean;
  queueIfSimilar: boolean;
  minSimilarity: number;
  onAutoQueueChange: (value: boolean) => void;
  onAllowFallbackChange: (value: boolean) => void;
  onAllowSimilarChange: (value: boolean) => void;
  onQueueIfSimilarChange: (value: boolean) => void;
  onMinSimilarityChange: (value: number) => void;
  onLoad: () => void;
  onPreviewBranchMatch: () => void;
  onRunRouteAction: (action: KnowledgeBaseSpotRouteAction) => void;
}

export function RealAnswerPanel({
  answer,
  branchPreview,
  spotRouteDecision,
  message,
  isBusy,
  autoQueue,
  allowFallback,
  allowSimilar,
  queueIfSimilar,
  minSimilarity,
  onAutoQueueChange,
  onAllowFallbackChange,
  onAllowSimilarChange,
  onQueueIfSimilarChange,
  onMinSimilarityChange,
  onLoad,
  onPreviewBranchMatch,
  onRunRouteAction,
}: RealAnswerPanelProps) {
  const recommendation = answer?.recommendation ?? null;
  const analysis = answer?.analysis ?? answer?.detail?.analysis ?? null;

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Real Answer</h2>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onPreviewBranchMatch}>
          Проверить ветку
        </button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={onLoad}>
          {isBusy ? "Ищем..." : "Получить real answer"}
        </button>
      </div>

      <div className="form-grid">
        <label className="check-row">
          <input type="checkbox" checked={autoQueue} onChange={(event) => onAutoQueueChange(event.target.checked)} />
          Auto queue solver
        </label>
        <label className="check-row">
          <input type="checkbox" checked={allowFallback} onChange={(event) => onAllowFallbackChange(event.target.checked)} />
          Разрешить fallback
        </label>
        <label className="check-row">
          <input type="checkbox" checked={allowSimilar} onChange={(event) => onAllowSimilarChange(event.target.checked)} />
          Искать похожее
        </label>
        <label className="check-row">
          <input type="checkbox" checked={queueIfSimilar} onChange={(event) => onQueueIfSimilarChange(event.target.checked)} />
          Считать exact при похожем
        </label>
        <label>
          Min similarity
          <input type="number" min="0" max="1" step="0.05" value={minSimilarity} onChange={(event) => onMinSimilarityChange(Number(event.target.value) || 0)} />
        </label>
      </div>

      {message && <p className="muted">{message}</p>}
      {spotRouteDecision && (
        <div className="preview-block">
          <strong>Что делать дальше</strong>
          <div className="metric-grid">
            <Metric label="Route" value={spotRouteDecision.route} />
            <Metric label="Confidence" value={spotRouteDecision.confidence} />
            <Metric label="Primary action" value={spotRouteDecision.primary_action} />
            <Metric label="Can answer" value={spotRouteDecision.can_answer_now ? "yes" : "no"} />
          </div>
          <p className="muted">{spotRouteDecision.reason}</p>
          {spotRouteDecision.job_id && <p className="muted">Queued exact solve job: {spotRouteDecision.job_id}</p>}
          <RouteActionButtons decision={spotRouteDecision} isBusy={isBusy} onRun={onRunRouteAction} />
          {spotRouteDecision.secondary_actions.length > 0 && (
            <div className="library-list">
              <strong>Secondary actions</strong>
              {spotRouteDecision.secondary_actions.map((action) => (
                <div className="library-item preview-item" key={action}>
                  <span>{action}</span>
                </div>
              ))}
            </div>
          )}
          {spotRouteDecision.candidate_branch && (
            <div className="library-list">
              <strong>Candidate branch draft</strong>
              <div className="library-item preview-item">
                <span>{spotRouteDecision.candidate_branch.recommended_scope_name}</span>
                <span>{spotRouteDecision.candidate_branch.position_family}</span>
                <span>{spotRouteDecision.candidate_branch.stack_depth}</span>
                <span>{spotRouteDecision.candidate_branch.action_line}</span>
              </div>
            </div>
          )}
        </div>
      )}
      {branchPreview && (
        <div className="preview-block">
          <div className="metric-grid">
            <Metric label="Match" value={branchPreview.status} />
            <Metric label="Next" value={branchPreview.recommended_next_action} />
            <Metric label="Spot" value={branchPreview.spot_id ?? "-"} />
            <Metric label="Candidates" value={String(branchPreview.candidate_branches.length)} />
          </div>
          {branchPreview.missing_reason && <p className="muted">{branchPreview.missing_reason}</p>}
          {branchPreview.matched_branch && (
            <div className="library-list">
              <strong>Точная ветка</strong>
              <BranchRow branch={branchPreview.matched_branch} />
            </div>
          )}
          {branchPreview.candidate_branches.length > 0 && (
            <div className="library-list">
              <strong>Кандидаты веток</strong>
              {branchPreview.candidate_branches.map((branch) => (
                <BranchRow key={`${branch.build_id}-${branch.branch_key}`} branch={branch} />
              ))}
            </div>
          )}
        </div>
      )}
      {!answer && <p className="muted">Real Answer сначала ищет готовое solver-решение, затем cache, затем ставит задачу или показывает fallback.</p>}

      {answer && (
        <div className="preview-block">
          <div className="metric-grid">
            <Metric label="Status" value={answer.status} />
            <Metric label="Source" value={answer.source} />
            <Metric label="Solver" value={answer.solver_kind ?? "-"} />
            <Metric label="Quality" value={answer.quality_status ?? "-"} />
            <Metric label="Branch" value={answer.branch_usage_status ?? "-"} />
            <Metric label="Job" value={answer.job_id ? String(answer.job_id) : "-"} />
            <Metric label="Similarity" value={answer.similarity_score != null ? `${(answer.similarity_score * 100).toFixed(1)}%` : "-"} />
          </div>

          {answer.is_demo_solver && <p className="muted">Важно: это demo/fake solver output, не настоящее GTO-решение.</p>}
          {answer.is_real_solver && <p className="muted">Источник: real solver result.</p>}

          <div className="library-list">
            <div className="library-item preview-item">
              <span>spot: {answer.spot_id ?? "-"}</span>
              <span>config: {answer.config_id ?? "-"}</span>
              <span>solution: {answer.solution_id ?? "-"}</span>
              <span>branch: {answer.branch_key ?? "-"}</span>
              <span>branch build: {answer.branch_build_id ?? "-"}</span>
            </div>
          </div>

          {answer.source === "similar_library" && (
            <div className="library-list">
              <strong>Похожее решение, не exact GTO</strong>
              <div className="library-item preview-item">
                <span>matched spot: {answer.matched_spot_id ?? "-"}</span>
                <span>matched solution: {answer.matched_solution_id ?? "-"}</span>
                <span>similarity: {answer.similarity_score != null ? `${(answer.similarity_score * 100).toFixed(1)}%` : "-"}</span>
              </div>
              <ReasonList title="Почему похоже" values={answer.match_reasons} />
              <ReasonList title="Предупреждения" values={answer.match_warnings} />
            </div>
          )}

          {recommendation?.recommended_action ? (
            <div className="library-list">
              <strong>Рекомендация сейчас</strong>
              <ActionRow action={recommendation.recommended_action} />
              <div className="metric-grid">
                <Metric label="EV best" value={recommendation.best_ev_bb != null ? `${recommendation.best_ev_bb.toFixed(2)}bb` : "-"} />
                <Metric label="Freq best" value={recommendation.best_frequency_percent != null ? `${recommendation.best_frequency_percent.toFixed(1)}%` : "-"} />
                <Metric label="Profit" value={recommendation.profitability_percent != null ? `${recommendation.profitability_percent.toFixed(1)}%` : "-"} />
                <Metric label="Confidence" value={`${(recommendation.confidence * 100).toFixed(1)}%`} />
              </div>
              {recommendation.warning && <p className="muted">{recommendation.warning}</p>}
              <strong>Варианты</strong>
              {recommendation.actions.map((action) => (
                <ActionRow key={`${action.action_type}-${action.amount}-${action.label}`} action={action} />
              ))}
            </div>
          ) : analysis ? (
            <div className="library-list">
              <strong>Рекомендация</strong>
              <FallbackActionRow action={analysis.recommended_action} />
              <strong>Варианты</strong>
              {analysis.action_evaluations.map((action) => (
                <FallbackActionRow key={`${action.action_type}-${action.amount}-${action.label}`} action={action} />
              ))}
            </div>
          ) : (
            <p className="muted">Готового анализа пока нет.</p>
          )}
        </div>
      )}
    </section>
  );
}

function ReasonList({ title, values }: { title: string; values: string[] }) {
  if (values.length === 0) return null;
  return (
    <div className="library-list">
      <strong>{title}</strong>
      {values.map((value) => (
        <div className="library-item preview-item" key={value}>
          <span>{value}</span>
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

function RouteActionButtons({
  decision,
  isBusy,
  onRun,
}: {
  decision: KnowledgeBaseSpotRouteDecisionResponse;
  isBusy: boolean;
  onRun: (action: KnowledgeBaseSpotRouteAction) => void;
}) {
  const actions: Array<{ action: KnowledgeBaseSpotRouteAction; label: string }> = [];
  if (decision.route === "use_exact_answer") {
    actions.push({ action: "get_real_answer", label: "Получить точный ответ" });
  } else if (decision.route === "use_active_branch_answer") {
    actions.push({ action: "get_real_answer", label: "Ответ из active branch" });
  } else if (decision.route === "queue_exact_solve") {
    actions.push({ action: "queue_exact_solve", label: "Досчитать exact spot" });
  } else if (decision.route === "use_similar_with_warning") {
    actions.push({ action: "use_similar_with_warning", label: "Показать похожий ответ" });
    actions.push({ action: "queue_exact_solve", label: "Досчитать exact spot" });
  } else if (decision.route === "create_branch_candidate") {
    actions.push({ action: "create_branch_candidate", label: "Подготовить branch candidate" });
  }
  if (actions.length === 0) return null;
  return (
    <div className="button-row">
      {actions.map((item) => (
        <button className="secondary-button" type="button" disabled={isBusy} key={item.action} onClick={() => onRun(item.action)}>
          {item.label}
        </button>
      ))}
    </div>
  );
}

function BranchRow({ branch }: { branch: KnowledgeBaseBranchMatchPreviewResponse["candidate_branches"][number] }) {
  return (
    <div className="library-item preview-item">
      <strong>{branch.branch_key}</strong>
      <span>{branch.usage_status}</span>
      <span>build: {branch.build_id}</span>
      <span>solved: {branch.solved_count}/{branch.planned_count}</span>
    </div>
  );
}

function ActionRow({ action }: { action: RecommendationAction }) {
  return (
    <div className="library-item preview-item">
      <strong>{action.label}</strong>
      <span>EV: {action.ev_bb.toFixed(2)}bb</span>
      <span>Delta: {action.ev_delta_from_best.toFixed(2)}bb</span>
      <span>Freq: {action.frequency_percent.toFixed(1)}%</span>
      <span>Profit: {action.profitability_percent.toFixed(1)}%</span>
      <span>{action.verdict}</span>
    </div>
  );
}

function FallbackActionRow({ action }: { action: ActionEvaluation }) {
  return (
    <div className="library-item preview-item">
      <strong>{action.label}</strong>
      <span>EV: {action.ev_bb.toFixed(2)}bb</span>
      <span>Freq: {action.frequency_percent.toFixed(1)}%</span>
      <span>{action.verdict}</span>
    </div>
  );
}
