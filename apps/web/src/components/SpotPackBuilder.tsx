import { useEffect, useState } from "react";

import type { ActionLineTemplateRead, RangeProfileRead, SpotPackItemRead, SpotPackPreviewResponse, SpotPackRead, SpotPackTemplateRead, SolverConfigRead } from "../api/types";

const BOARD_TEXTURES = ["dry", "wet", "paired", "monotone", "two_tone", "low", "broadway", "connected"];
const RUNOUT_TEXTURES = ["blank", "brick", "overcard", "flush_completing", "straight_completing", "pairing_board", "low_card", "broadway", "same_suit"];
const HERO_BUCKETS = [
  "top_pair",
  "second_pair",
  "third_pair",
  "overpair",
  "set",
  "flush_draw",
  "nut_flush_draw",
  "gutshot",
  "open_ended_straight_draw",
  "combo_draw",
  "overcards",
  "ace_high",
  "air",
];
const POSITIONS = ["BTN_vs_BB", "SB_vs_BB", "CO_vs_BTN", "BB_vs_UTG"] as const;
const STREETS = ["flop", "turn", "river"] as const;
const STACKS = [20, 30, 40, 60, 100];

interface SpotPackBuilderProps {
  packs: SpotPackRead[];
  configs: SolverConfigRead[];
  templates: SpotPackTemplateRead[];
  actionLineTemplates: ActionLineTemplateRead[];
  rangeProfiles: RangeProfileRead[];
  preview: SpotPackPreviewResponse | null;
  browserItems: SpotPackItemRead[];
  message: string | null;
  isBusy: boolean;
  onPreview: (params: SpotPackFormState) => void;
  onGenerate: (params: SpotPackFormState) => void;
  onCreateBatch: (packId: string, configId: string, filters: SpotPackBatchFilters) => void;
  onLoadItems: (packId: string) => void;
}

export interface SpotPackFormState {
  name: string;
  positionFamily: "BTN_vs_BB" | "SB_vs_BB" | "CO_vs_BTN" | "BB_vs_UTG";
  stackBb: number;
  potBb: number;
  maxBoards: number;
  handsPerBoard: number;
  boardTextures: string[];
  heroBuckets: string[];
  runoutTextures: string[];
  actionLineTemplateId: string;
  actionLineTags: string[];
  rangeProfileId: string;
  configId: string;
  street: "flop" | "turn" | "river";
  maxRunoutsPerBoard: number;
}

export interface SpotPackBatchFilters {
  boardTags: string[];
  heroTags: string[];
  runoutTags: string[];
  actionLineTags: string[];
  rangeProfileIds: string[];
  street?: "flop" | "turn" | "river";
  nodePath?: string;
}

export function SpotPackBuilder({
  packs,
  configs,
  templates,
  actionLineTemplates,
  rangeProfiles,
  preview,
  browserItems,
  message,
  isBusy,
  onPreview,
  onGenerate,
  onCreateBatch,
  onLoadItems,
}: SpotPackBuilderProps) {
  const [form, setForm] = useState<SpotPackFormState>({
    name: "BTN vs BB flop starter pack",
    positionFamily: "BTN_vs_BB",
    street: "flop",
    stackBb: 30,
    potBb: 6.5,
    maxBoards: 12,
    maxRunoutsPerBoard: 2,
    handsPerBoard: 2,
    boardTextures: ["dry", "wet", "paired"],
    heroBuckets: ["top_pair", "flush_draw", "air"],
    runoutTextures: ["blank", "overcard", "flush_completing"],
    actionLineTemplateId: "",
    actionLineTags: [],
    rangeProfileId: "",
    configId: configs[0]?.config_id ?? "",
  });
  const [filters, setFilters] = useState<SpotPackBatchFilters>({ boardTags: [], heroTags: [], runoutTags: [], actionLineTags: [], rangeProfileIds: [] });
  const selectedConfigId = form.configId || configs[0]?.config_id || "";
  const canGenerate = selectedConfigId && form.boardTextures.length > 0 && form.heroBuckets.length > 0;

  useEffect(() => {
    if (!form.configId && configs[0]?.config_id) {
      setForm((current) => ({ ...current, configId: configs[0].config_id }));
    }
  }, [configs, form.configId]);

  function updateList(key: "boardTextures" | "heroBuckets" | "runoutTextures", value: string) {
    setForm((current) => {
      const exists = current[key].includes(value);
      return { ...current, [key]: exists ? current[key].filter((item) => item !== value) : [...current[key], value] };
    });
  }

  function updateFilter(key: "boardTags" | "heroTags" | "runoutTags" | "actionLineTags" | "rangeProfileIds", value: string) {
    setFilters((current) => {
      const exists = current[key].includes(value);
      return { ...current, [key]: exists ? current[key].filter((item) => item !== value) : [...current[key], value] };
    });
  }

  function applyTemplate(templateId: string) {
    const template = templates.find((item) => item.template_id === templateId);
    if (!template) return;
    setForm((current) => ({
      ...current,
      name: template.name,
      positionFamily: template.position_family as SpotPackFormState["positionFamily"],
      street: template.street as SpotPackFormState["street"],
      stackBb: template.stack_bb,
      potBb: template.pot_bb,
      maxBoards: template.max_boards,
      maxRunoutsPerBoard: template.max_runouts_per_board,
      handsPerBoard: template.hands_per_board,
      boardTextures: template.board_textures,
      heroBuckets: template.hero_buckets,
      runoutTextures: template.runout_textures,
    }));
  }

  const compatibleActionLines = actionLineTemplates.filter(
    (template) => template.street === form.street && template.position_family === form.positionFamily,
  );
  const selectedActionLine = compatibleActionLines.find((template) => template.template_id === form.actionLineTemplateId);
  const compatibleRangeProfiles = rangeProfiles.filter((profile) => {
    if (profile.street !== form.street || profile.position_family !== form.positionFamily) return false;
    if (!selectedActionLine) return true;
    return selectedActionLine.tags.some((tag) => profile.action_line_tags.includes(tag)) || profile.node_path_patterns.includes(selectedActionLine.node_path);
  });
  const selectedRangeProfile = compatibleRangeProfiles.find((profile) => profile.profile_id === form.rangeProfileId);

  const request = { ...form, configId: selectedConfigId };

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Генератор spot packs</h2>
        <div className="button-row">
          <button className="secondary-button" type="button" disabled={isBusy || !canGenerate} onClick={() => onPreview(request)}>
            Preview
          </button>
          <button className="secondary-button" type="button" disabled={isBusy || !canGenerate} onClick={() => onGenerate(request)}>
            Создать pack
          </button>
        </div>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="form-grid">
        <label>
          Шаблон
          <select defaultValue="" onChange={(event) => applyTemplate(event.target.value)}>
            <option value="">Выбрать...</option>
            {templates.map((template) => (
              <option key={template.template_id} value={template.template_id}>{template.name}</option>
            ))}
          </select>
        </label>
        <label>
          Название
          <input value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} />
        </label>
        <label>
          Улица
          <select value={form.street} onChange={(event) => setForm((current) => ({ ...current, street: event.target.value as SpotPackFormState["street"] }))}>
            {STREETS.map((street) => <option key={street} value={street}>{street}</option>)}
          </select>
        </label>
        <label>
          Линия действий
          <select value={form.actionLineTemplateId} onChange={(event) => setForm((current) => ({ ...current, actionLineTemplateId: event.target.value, rangeProfileId: "" }))}>
            <option value="">Default check-to-hero</option>
            {compatibleActionLines.map((template) => <option key={template.template_id} value={template.template_id}>{template.name}</option>)}
          </select>
        </label>
        <label>
          Профиль диапазонов
          <select value={form.rangeProfileId} onChange={(event) => setForm((current) => ({ ...current, rangeProfileId: event.target.value }))}>
            <option value="">Диапазоны из solver config</option>
            {compatibleRangeProfiles.map((profile) => <option key={profile.profile_id} value={profile.profile_id}>{profile.name}</option>)}
          </select>
        </label>
        <label>
          Позиции
          <select value={form.positionFamily} onChange={(event) => setForm((current) => ({ ...current, positionFamily: event.target.value as SpotPackFormState["positionFamily"] }))}>
            {POSITIONS.map((position) => <option key={position} value={position}>{position}</option>)}
          </select>
        </label>
        <label>
          Solver config
          <select value={selectedConfigId} onChange={(event) => setForm((current) => ({ ...current, configId: event.target.value }))}>
            {configs.map((config) => <option key={config.config_id} value={config.config_id}>{config.name}</option>)}
          </select>
        </label>
        <label>
          Стек
          <select value={form.stackBb} onChange={(event) => setForm((current) => ({ ...current, stackBb: Number(event.target.value) }))}>
            {STACKS.map((stack) => <option key={stack} value={stack}>{stack}bb</option>)}
          </select>
        </label>
        <NumberInput label="Банк, BB" value={form.potBb} onChange={(potBb) => setForm((current) => ({ ...current, potBb }))} />
        <NumberInput label="Макс. досок" value={form.maxBoards} onChange={(maxBoards) => setForm((current) => ({ ...current, maxBoards }))} />
        <NumberInput label="Runouts на доску" value={form.maxRunoutsPerBoard} onChange={(maxRunoutsPerBoard) => setForm((current) => ({ ...current, maxRunoutsPerBoard }))} />
        <NumberInput label="Рук на доску" value={form.handsPerBoard} onChange={(handsPerBoard) => setForm((current) => ({ ...current, handsPerBoard }))} />
      </div>
      <ToggleGroup title="Текстуры досок" values={BOARD_TEXTURES} selected={form.boardTextures} onToggle={(value) => updateList("boardTextures", value)} />
      {form.street !== "flop" && <ToggleGroup title="Текстуры runout" values={RUNOUT_TEXTURES} selected={form.runoutTextures} onToggle={(value) => updateList("runoutTextures", value)} />}
      <ToggleGroup title="Категории руки героя" values={HERO_BUCKETS} selected={form.heroBuckets} onToggle={(value) => updateList("heroBuckets", value)} />
      {preview && (
        <div className="preview-block">
          <strong>Preview: {preview.quality.total_spots} spots, {preview.quality.unique_boards} boards, {preview.quality.unique_hero_hands} hands</strong>
          {selectedActionLine && <span className="muted">Node: {selectedActionLine.node_path}</span>}
          {selectedRangeProfile && <span className="muted">Range: {selectedRangeProfile.name}</span>}
          {preview.quality.warnings.map((warning) => <span key={warning} className="muted">{warning}</span>)}
          <div className="library-list">
            {preview.items.slice(0, 10).map((item) => (
              <div className="library-item preview-item" key={item.spot_id}>
                <strong>{item.board_cards.join(" ")} / {item.hero_cards.join(" ")}</strong>
                <span>{item.node_path || item.board_tags.join(", ")}</span>
                {item.range_profile_name && <span>Range: {item.range_profile_name}</span>}
                <span>{[...item.hero_tags, ...item.runout_tags, ...item.action_line_tags].join(", ")}</span>
              </div>
            ))}
          </div>
        </div>
      )}
      <ToggleGroup title="Фильтр batch по доскам" values={BOARD_TEXTURES} selected={filters.boardTags} onToggle={(value) => updateFilter("boardTags", value)} />
      <ToggleGroup title="Фильтр batch по рукам" values={HERO_BUCKETS} selected={filters.heroTags} onToggle={(value) => updateFilter("heroTags", value)} />
      <ToggleGroup title="Фильтр batch по runout" values={RUNOUT_TEXTURES} selected={filters.runoutTags} onToggle={(value) => updateFilter("runoutTags", value)} />
      <ToggleGroup title="Фильтр batch по линии" values={Array.from(new Set(actionLineTemplates.flatMap((template) => template.tags)))} selected={filters.actionLineTags} onToggle={(value) => updateFilter("actionLineTags", value)} />
      <ToggleGroup title="Фильтр batch по range profile" values={rangeProfiles.map((profile) => profile.profile_id)} selected={filters.rangeProfileIds} onToggle={(value) => updateFilter("rangeProfileIds", value)} />
      <div className="library-list">
        {packs.slice(0, 5).map((pack) => (
          <div className="library-item spot-pack-item" key={pack.pack_id}>
            <div>
              <strong>{pack.name}</strong>
              <span className="muted">{pack.position_family}, {pack.street}, {pack.total_count} spots</span>
            </div>
            <div className="button-row">
              <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onLoadItems(pack.pack_id)}>
                Items
              </button>
              <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onCreateBatch(pack.pack_id, pack.config_id, { ...filters, rangeProfileIds: selectedRangeProfile ? [selectedRangeProfile.profile_id] : filters.rangeProfileIds, nodePath: selectedActionLine?.node_path })}>
                Создать batch
              </button>
            </div>
          </div>
        ))}
        {packs.length === 0 && <p className="muted">Spot packs пока не созданы.</p>}
      </div>
      {browserItems.length > 0 && (
        <div className="preview-block">
          <strong>Items browser</strong>
          <div className="library-list">
            {browserItems.map((item) => {
              const tags = safeJson(item.tags_json);
              return (
                <div className="library-item preview-item" key={item.id}>
                  <strong>{JSON.parse(item.board_cards_json).join(" ")} / {JSON.parse(item.hero_cards_json).join(" ")}</strong>
                  <span>{[...(tags.board ?? []), ...(tags.runout ?? [])].join(", ")}</span>
                  <span>{[...(tags.hero ?? []), ...(tags.action_line ?? []), ...(tags.range_profile_tags ?? [])].join(", ")}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}

function safeJson(value: string): { board?: string[]; hero?: string[]; runout?: string[]; action_line?: string[]; range_profile_tags?: string[] } {
  try {
    return JSON.parse(value) as { board?: string[]; hero?: string[]; runout?: string[]; action_line?: string[]; range_profile_tags?: string[] };
  } catch {
    return {};
  }
}

function ToggleGroup({ title, values, selected, onToggle }: { title: string; values: string[]; selected: string[]; onToggle: (value: string) => void }) {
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

function NumberInput({ label, value, onChange }: { label: string; value: number; onChange: (value: number) => void }) {
  return (
    <label>
      {label}
      <input type="number" min="1" step="0.5" value={value} onChange={(event) => onChange(Number(event.target.value) || 1)} />
    </label>
  );
}
