import { useState } from "react";

import type { ActionEvaluation, DrillAnswerResponse, DrillSessionItemRead, DrillSessionResponse, ReviewActionRequest } from "../api/types";

interface DrillSessionPanelProps {
  session: DrillSessionResponse | null;
  answer: DrillAnswerResponse | null;
  message: string | null;
  isBusy: boolean;
  onAnswer: (itemId: number, selectedAction: string, selectedAmount: number | null) => void;
  onSkip: (itemId: number) => void;
  onReviewAction: (markId: number, action: ReviewActionRequest["action"]) => void;
}

export function DrillSessionPanel({ session, answer, message, isBusy, onAnswer, onSkip, onReviewAction }: DrillSessionPanelProps) {
  const currentItem = session?.current_item ?? null;
  const [selectedAction, setSelectedAction] = useState("");
  const [selectedAmount, setSelectedAmount] = useState("");

  function submit(item: DrillSessionItemRead) {
    if (!selectedAction) return;
    onAnswer(item.id, selectedAction, selectedAmount ? Number(selectedAmount) : null);
    setSelectedAction("");
    setSelectedAmount("");
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Drill-сессия</h2>
        {session && <span className="muted">{session.session.status} / {session.summary.answered_count + session.summary.skipped_count}/{session.summary.total_count}</span>}
      </div>
      {message && <p className="muted">{message}</p>}
      {!session && <p className="muted">Начните сессию из drill-рекомендаций, чтобы пройти споты как тренировку.</p>}
      {session && (
        <div className="preview-block">
          <div className="metric-grid">
            <Metric label="Accuracy" value={`${session.summary.accuracy_percent.toFixed(1)}%`} />
            <Metric label="Верно" value={String(session.summary.correct_count)} />
            <Metric label="Ошибки" value={String(session.summary.incorrect_count)} />
            <Metric label="Skip" value={String(session.summary.skipped_count)} />
            <Metric label="Pending" value={String(session.summary.pending_count)} />
            <Metric label="Ungraded" value={String(session.summary.ungraded_count)} />
          </div>
          {currentItem ? (
            <div className="library-list">
              <CurrentItem item={currentItem} />
              <ActionChooser
                item={currentItem}
                selectedAction={selectedAction}
                selectedAmount={selectedAmount}
                onAction={setSelectedAction}
                onAmount={setSelectedAmount}
              />
              <div className="button-row">
                <button className="secondary-button" type="button" disabled={isBusy || !selectedAction} onClick={() => submit(currentItem)}>Ответить</button>
                <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onSkip(currentItem.id)}>Пропустить</button>
              </div>
            </div>
          ) : (
            <p className="muted">Сессия завершена. Можно создать новую из рекомендаций.</p>
          )}
          {answer && <AnswerReveal answer={answer} onReviewAction={onReviewAction} />}
        </div>
      )}
    </section>
  );
}

function CurrentItem({ item }: { item: DrillSessionItemRead }) {
  const detail = item.detail;
  if (!detail) return <p className="muted">Detail для этого item недоступен.</p>;
  return (
    <div className="library-item preview-item">
      <strong>{detail.situation.board_cards.join(" ")} / {detail.situation.hero_cards.join(" ")}</strong>
      <span>{detail.spot.street} / {detail.spot.position_family}</span>
      <span>pot: {detail.situation.pot_size} / bet: {detail.situation.current_bet}</span>
      <span>{detail.node_path ?? "node: -"}</span>
    </div>
  );
}

function ActionChooser({
  item,
  selectedAction,
  selectedAmount,
  onAction,
  onAmount,
}: {
  item: DrillSessionItemRead;
  selectedAction: string;
  selectedAmount: string;
  onAction: (value: string) => void;
  onAmount: (value: string) => void;
}) {
  const actions = buildActions(item);
  return (
    <div className="form-grid">
      <label>
        Действие
        <select value={selectedAction} onChange={(event) => onAction(event.target.value)}>
          <option value="">Выберите</option>
          {actions.map((action) => <option key={`${action.action_type}-${action.amount}`} value={action.action_type}>{action.label}</option>)}
        </select>
      </label>
      <label>
        Размер
        <input type="number" min="0" step="0.1" value={selectedAmount} onChange={(event) => onAmount(event.target.value)} />
      </label>
    </div>
  );
}

function AnswerReveal({ answer, onReviewAction }: { answer: DrillAnswerResponse; onReviewAction: (markId: number, action: ReviewActionRequest["action"]) => void }) {
  const result = answer.is_correct === null || answer.is_correct === undefined ? "Без оценки" : answer.is_correct ? "Верно" : "Ошибка";
  return (
    <div className="library-list">
      <strong>Ответ: {result}</strong>
      <div className="library-item preview-item">
        <span>Ваш выбор: {answer.item.selected_action ?? "-"} {answer.item.selected_amount ?? ""}</span>
        <span>Solver: {answer.expected_action ?? "-"} {answer.expected_amount ?? ""}</span>
        <span>{answer.explanation}</span>
      </div>
      <div className="button-row">
        <button className="secondary-button" type="button" onClick={() => onReviewAction(answer.item.mark_id, "done")}>Done</button>
        <button className="secondary-button" type="button" onClick={() => onReviewAction(answer.item.mark_id, "again")}>Again</button>
        <button className="secondary-button" type="button" onClick={() => onReviewAction(answer.item.mark_id, "later")}>Later</button>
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

function buildActions(item: DrillSessionItemRead): Array<Pick<ActionEvaluation, "action_type" | "amount" | "label">> {
  const evaluations = item.detail?.action_evaluations ?? [];
  if (evaluations.length > 0) {
    return evaluations.map((evaluation) => ({ action_type: evaluation.action_type, amount: evaluation.amount, label: evaluation.label }));
  }
  return [
    { action_type: "check", amount: 0, label: "Check" },
    { action_type: "bet", amount: 0, label: "Bet" },
    { action_type: "call", amount: 0, label: "Call" },
    { action_type: "fold", amount: 0, label: "Fold" },
    { action_type: "raise", amount: 0, label: "Raise" },
  ];
}
