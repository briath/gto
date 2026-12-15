import { useState } from "react";

import type { ReviewActionRequest, ReviewQueueItem, ReviewQueueRequest, ReviewQueueResponse, SolutionDetailResponse } from "../api/types";

const MARK_TYPES = ["review", "hard", "mistake", "favorite"] as const;
const STATUSES = ["open", "done", "snoozed", "archived"] as const;

interface ReviewQueuePanelProps {
  queue: ReviewQueueResponse | null;
  message: string | null;
  isBusy: boolean;
  onLoad: (payload: ReviewQueueRequest) => void;
  onAction: (markId: number, action: ReviewActionRequest["action"]) => void;
  onOpenDetail: (detail: SolutionDetailResponse) => void;
}

export function ReviewQueuePanel({ queue, message, isBusy, onLoad, onAction, onOpenDetail }: ReviewQueuePanelProps) {
  const [filters, setFilters] = useState<ReviewQueueRequest>({
    mark_types: ["review", "hard", "mistake"],
    status: "open",
    due_only: false,
    limit: 20,
    offset: 0,
  });

  function toggleMarkType(markType: ReviewQueueRequest["mark_types"][number]) {
    setFilters((current) => {
      const exists = current.mark_types.includes(markType);
      return { ...current, mark_types: exists ? current.mark_types.filter((item) => item !== markType) : [...current.mark_types, markType], offset: 0 };
    });
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Очередь повторения</h2>
        <button className="secondary-button" type="button" disabled={isBusy || filters.mark_types.length === 0} onClick={() => onLoad(filters)}>
          {isBusy ? "Загружаем..." : "Обновить"}
        </button>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="form-grid">
        <label>
          Статус
          <select value={filters.status ?? ""} onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value ? event.target.value as ReviewQueueRequest["status"] : null, offset: 0 }))}>
            <option value="">Все</option>
            {STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
          </select>
        </label>
        <label className="check-row">
          <input type="checkbox" checked={filters.due_only} onChange={() => setFilters((current) => ({ ...current, due_only: !current.due_only, offset: 0 }))} />
          Только due now
        </label>
      </div>
      <div className="toggle-block">
        <strong>Типы marks</strong>
        <div className="toggle-grid">
          {MARK_TYPES.map((markType) => (
            <label key={markType} className="check-row">
              <input type="checkbox" checked={filters.mark_types.includes(markType)} onChange={() => toggleMarkType(markType)} />
              {markType}
            </label>
          ))}
        </div>
      </div>
      {queue && (
        <div className="preview-block">
          <strong>Всего: {queue.total_count} / open: {queue.open_count} / due: {queue.due_count}</strong>
          <div className="library-list">
            {queue.items.map((item) => <QueueItem key={item.mark.id} item={item} isBusy={isBusy} onAction={onAction} onOpenDetail={onOpenDetail} />)}
            {queue.items.length === 0 && <p className="muted">Очередь пустая.</p>}
          </div>
        </div>
      )}
    </section>
  );
}

function QueueItem({ item, isBusy, onAction, onOpenDetail }: { item: ReviewQueueItem; isBusy: boolean; onAction: (markId: number, action: ReviewActionRequest["action"]) => void; onOpenDetail: (detail: SolutionDetailResponse) => void }) {
  return (
    <div className="library-item preview-item">
      <strong>{item.detail.situation.board_cards.join(" ")} / {item.detail.situation.hero_cards.join(" ")}</strong>
      <span>{item.mark.mark_type}, {item.mark.status}, reviews: {item.mark.review_count}</span>
      <span>{item.due_now ? "due now" : `next: ${item.mark.next_review_at ?? "-"}`}</span>
      <span>{item.detail.node_path ?? "node: -"}</span>
      <span>{item.detail.recommended_action?.label ?? "unsolved"}</span>
      <div className="button-row">
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onOpenDetail(item.detail)}>Open detail</button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onAction(item.mark.id, "done")}>Done</button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onAction(item.mark.id, "again")}>Again</button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onAction(item.mark.id, "later")}>Later</button>
        <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onAction(item.mark.id, "archive")}>Archive</button>
      </div>
    </div>
  );
}
