import type { SolverStatus } from "../api/types";

interface SolverStatusPanelProps {
  status: SolverStatus | null;
}

export function SolverStatusPanel({ status }: SolverStatusPanelProps) {
  if (!status) {
    return (
      <section className="panel solver-status-panel">
        <h2>Статус solver</h2>
        <p className="muted">Проверяем конфигурацию...</p>
      </section>
    );
  }

  const isRealReady = status.real_solver_enabled && status.binary_found;

  return (
    <section className="panel solver-status-panel">
      <div className="panel-header">
        <h2>Статус solver</h2>
        <span className={isRealReady ? "source-badge real-badge" : "source-badge"}>
          {isRealReady ? "real" : "fake"}
        </span>
      </div>
      <div className="solver-status-grid">
        <StatusItem label="Выбранный adapter" value={status.selected_adapter} />
        <StatusItem label="Тип solver" value={status.solver_kind} />
        <StatusItem label="Real solver" value={status.real_solver_enabled ? "включен" : "выключен"} />
        <StatusItem label="Команда" value={status.command_configured ? "задана" : "не задана"} />
        <StatusItem label="Binary" value={status.binary_found ? "найден" : "не найден"} />
        <StatusItem label="Fallback" value={status.fallback} />
      </div>
      {!isRealReady && (
        <p className="muted">
          Сейчас используется fake solver для проверки пайплайна. Настоящий TexasSolver подключается через переменные
          окружения `REAL_SOLVER_ENABLED`, `REAL_SOLVER_KIND` и `REAL_SOLVER_COMMAND`.
        </p>
      )}
      {status.version && <p className="muted">Версия: {status.version}</p>}
    </section>
  );
}

function StatusItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

