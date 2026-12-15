import type { DecisionAnalysis, PokerSituation, SolutionRecordRead, SolverSettings } from "../api/types";

interface SpotLibraryPanelProps {
  analysis: DecisionAnalysis | null;
  situation: PokerSituation;
  settings: SolverSettings;
  solutions: SolutionRecordRead[];
  isSaving: boolean;
  message: string | null;
  onSave: () => void;
}

export function SpotLibraryPanel({
  analysis,
  solutions,
  isSaving,
  message,
  onSave,
}: SpotLibraryPanelProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Библиотека решений</h2>
        <button className="secondary-button" type="button" disabled={!analysis || isSaving} onClick={onSave}>
          {isSaving ? "Сохраняем..." : "Сохранить"}
        </button>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="library-list">
        {solutions.slice(0, 5).map((solution) => (
          <div className="library-item" key={solution.solution_id}>
            <strong>{solution.spot_id}</strong>
            <span>{solution.quality_status ?? "quality: -"}</span>
            <span>{solution.ev_source ?? "EV: -"}</span>
          </div>
        ))}
        {solutions.length === 0 && <p className="muted">Пока нет сохраненных решений.</p>}
      </div>
    </section>
  );
}
