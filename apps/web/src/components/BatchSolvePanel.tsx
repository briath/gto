import type { BatchSolveRead, SolutionRecordRead, SolverConfigRead } from "../api/types";

interface BatchSolvePanelProps {
  batches: BatchSolveRead[];
  solutions: SolutionRecordRead[];
  configs: SolverConfigRead[];
  message: string | null;
  isBusy: boolean;
  onCreate: () => void;
  onRun: (batchId: number) => void;
  onPause: (batchId: number) => void;
  onResume: (batchId: number) => void;
  onCancel: (batchId: number) => void;
  onRetryFailed: (batchId: number) => void;
}

export function BatchSolvePanel({
  batches,
  solutions,
  configs,
  message,
  isBusy,
  onCreate,
  onRun,
  onPause,
  onResume,
  onCancel,
  onRetryFailed,
}: BatchSolvePanelProps) {
  const canCreate = solutions.length > 0 && configs.length > 0;
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Пакетный solver</h2>
        <button className="secondary-button" type="button" disabled={!canCreate || isBusy} onClick={onCreate}>
          Создать batch
        </button>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="library-list">
        {batches.slice(0, 5).map((batch) => (
          <div className="library-item batch-item" key={batch.id}>
            <div>
              <strong>
                #{batch.id} {batch.name}
              </strong>
              <span className="muted">Статус: {batch.status}</span>
              {batch.last_error && <span className="muted">Ошибка: {batch.last_error}</span>}
            </div>
            <div className="batch-progress">
              <span>{batch.progress_percent.toFixed(1)}%</span>
              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${Math.min(batch.progress_percent, 100)}%` }} />
              </div>
              <span className="muted">
                готово {batch.done_count}/{batch.total_count}, ошибок {batch.failed_count}, пропущено {batch.skipped_count}
              </span>
            </div>
            <div className="batch-actions">
              <button className="secondary-button" type="button" disabled={isBusy || batch.queued_count === 0 || batch.status === "paused"} onClick={() => onRun(batch.id)}>
                Запустить 5
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || batch.status !== "running"} onClick={() => onPause(batch.id)}>
                Пауза
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || batch.status !== "paused"} onClick={() => onResume(batch.id)}>
                Продолжить
              </button>
              <button className="secondary-button" type="button" disabled={isBusy || batch.failed_count === 0} onClick={() => onRetryFailed(batch.id)}>
                Повторить ошибки
              </button>
              <button className="secondary-button danger-button" type="button" disabled={isBusy || ["done", "cancelled"].includes(batch.status)} onClick={() => onCancel(batch.id)}>
                Отменить
              </button>
            </div>
          </div>
        ))}
        {batches.length === 0 && <p className="muted">Batch-задач пока нет.</p>}
      </div>
    </section>
  );
}
