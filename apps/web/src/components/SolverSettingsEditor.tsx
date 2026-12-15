import type { SolverSettings } from "../api/types";
import { solverSettingsPresets } from "../presets";
import { RangeMatrixEditor } from "./RangeMatrixEditor";

interface SolverSettingsEditorProps {
  settings: SolverSettings;
  onChange: (settings: SolverSettings) => void;
}

export function SolverSettingsEditor({ settings, onChange }: SolverSettingsEditorProps) {
  function patch(patchValue: Partial<SolverSettings>) {
    onChange({ ...settings, ...patchValue });
  }

  function applyPreset(id: string) {
    const preset = solverSettingsPresets.find((item) => item.id === id);
    if (preset) onChange({ ...preset.settings });
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Настройки solver</h2>
        <select aria-label="Range preset" defaultValue="" onChange={(event) => applyPreset(event.target.value)}>
          <option value="" disabled>
            Пресет
          </option>
          {solverSettingsPresets.map((preset) => (
            <option key={preset.id} value={preset.id}>
              {preset.name}
            </option>
          ))}
        </select>
      </div>

      <RangeMatrixEditor
        ipRange={settings.ip_range}
        oopRange={settings.oop_range}
        onIpRangeChange={(ip_range) => patch({ ip_range })}
        onOopRangeChange={(oop_range) => patch({ oop_range })}
      />

      <div className="range-editor">
        <label>
          IP range
          <textarea value={settings.ip_range} onChange={(event) => patch({ ip_range: event.target.value })} />
        </label>
        <label>
          OOP range
          <textarea value={settings.oop_range} onChange={(event) => patch({ oop_range: event.target.value })} />
        </label>
      </div>

      <div className="form-grid">
        <label>
          Bet sizes
          <input value={settings.bet_sizes.join(",")} onChange={(event) => patch({ bet_sizes: parseNumberList(event.target.value) })} />
        </label>
        <label>
          Raise sizes
          <input value={settings.raise_sizes.join(",")} onChange={(event) => patch({ raise_sizes: parseNumberList(event.target.value) })} />
        </label>
        <NumberField label="Accuracy" value={settings.accuracy} step={0.001} onChange={(accuracy) => patch({ accuracy })} />
        <NumberField label="Iterations" value={settings.max_iteration} step={10} onChange={(max_iteration) => patch({ max_iteration })} />
        <NumberField label="Threads" value={settings.threads} step={1} onChange={(threads) => patch({ threads })} />
        <NumberField label="Dump rounds" value={settings.dump_rounds} step={1} onChange={(dump_rounds) => patch({ dump_rounds })} />
        <label className="toggle-inline">
          <input type="checkbox" checked={settings.all_in_enabled} onChange={(event) => patch({ all_in_enabled: event.target.checked })} />
          All-in branches
        </label>
      </div>
    </section>
  );
}

function NumberField({
  label,
  value,
  step,
  onChange,
}: {
  label: string;
  value: number;
  step: number;
  onChange: (value: number) => void;
}) {
  return (
    <label>
      {label}
      <input type="number" min="0" step={step} value={value} onChange={(event) => onChange(Number(event.target.value) || 0)} />
    </label>
  );
}

function parseNumberList(value: string): number[] {
  const parsed = value
    .split(",")
    .map((item) => Number(item.trim()))
    .filter((item) => Number.isFinite(item) && item > 0);
  return parsed.length > 0 ? parsed : [0.33];
}
