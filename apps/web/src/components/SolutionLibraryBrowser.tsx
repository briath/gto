import { useState } from "react";

import type { ActionLineTemplateRead, RangeProfileRead, SolutionLibrarySearchItem, SolutionLibrarySearchRequest, SolutionLibrarySearchResponse } from "../api/types";

const BOARD_TEXTURES = ["dry", "wet", "paired", "monotone", "two_tone", "low", "broadway", "connected"];
const RUNOUT_TEXTURES = ["blank", "brick", "overcard", "flush_completing", "straight_completing", "pairing_board", "low_card", "broadway", "same_suit"];
const HERO_BUCKETS = ["top_pair", "second_pair", "third_pair", "overpair", "set", "flush_draw", "nut_flush_draw", "gutshot", "open_ended_straight_draw", "combo_draw", "overcards", "ace_high", "air"];
const POSITIONS = ["BTN_vs_BB", "SB_vs_BB", "CO_vs_BTN", "BB_vs_UTG"] as const;
const STREETS = ["flop", "turn", "river"] as const;

interface SolutionLibraryBrowserProps {
  actionLineTemplates: ActionLineTemplateRead[];
  rangeProfiles: RangeProfileRead[];
  result: SolutionLibrarySearchResponse | null;
  message: string | null;
  isBusy: boolean;
  onSearch: (payload: SolutionLibrarySearchRequest) => void;
  onOpen: (item: SolutionLibrarySearchItem) => void;
}

export function SolutionLibraryBrowser({ actionLineTemplates, rangeProfiles, result, message, isBusy, onSearch, onOpen }: SolutionLibraryBrowserProps) {
  const [filters, setFilters] = useState<SolutionLibrarySearchRequest>({
    street: null,
    position_family: null,
    board_tags: [],
    hero_tags: [],
    runout_tags: [],
    action_line_tags: [],
    node_path: null,
    range_profile_ids: [],
    solved_status: "all",
    quality_status: null,
    limit: 25,
    offset: 0,
  });
  const actionLineTags = Array.from(new Set(actionLineTemplates.flatMap((template) => template.tags)));

  function toggleList(key: "board_tags" | "hero_tags" | "runout_tags" | "action_line_tags" | "range_profile_ids", value: string) {
    setFilters((current) => {
      const exists = current[key].includes(value);
      return { ...current, [key]: exists ? current[key].filter((item) => item !== value) : [...current[key], value], offset: 0 };
    });
  }

  function reset() {
    setFilters({
      street: null,
      position_family: null,
      board_tags: [],
      hero_tags: [],
      runout_tags: [],
      action_line_tags: [],
      node_path: null,
      range_profile_ids: [],
      solved_status: "all",
      quality_status: null,
      limit: 25,
      offset: 0,
    });
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Поиск по базе решений</h2>
        <div className="button-row">
          <button className="secondary-button" type="button" disabled={isBusy} onClick={() => onSearch(filters)}>
            {isBusy ? "Ищем..." : "Искать"}
          </button>
          <button className="secondary-button" type="button" disabled={isBusy} onClick={reset}>
            Сбросить
          </button>
        </div>
      </div>
      {message && <p className="muted">{message}</p>}
      <div className="form-grid">
        <label>
          Улица
          <select value={filters.street ?? ""} onChange={(event) => setFilters((current) => ({ ...current, street: event.target.value ? event.target.value as SolutionLibrarySearchRequest["street"] : null, offset: 0 }))}>
            <option value="">Все</option>
            {STREETS.map((street) => <option key={street} value={street}>{street}</option>)}
          </select>
        </label>
        <label>
          Позиции
          <select value={filters.position_family ?? ""} onChange={(event) => setFilters((current) => ({ ...current, position_family: event.target.value ? event.target.value as SolutionLibrarySearchRequest["position_family"] : null, offset: 0 }))}>
            <option value="">Все</option>
            {POSITIONS.map((position) => <option key={position} value={position}>{position}</option>)}
          </select>
        </label>
        <label>
          Статус
          <select value={filters.solved_status} onChange={(event) => setFilters((current) => ({ ...current, solved_status: event.target.value as SolutionLibrarySearchRequest["solved_status"], offset: 0 }))}>
            <option value="all">Все</option>
            <option value="solved">Решено</option>
            <option value="unsolved">Не решено</option>
            <option value="failed">Ошибка</option>
          </select>
        </label>
        <label>
          Quality
          <select value={filters.quality_status ?? ""} onChange={(event) => setFilters((current) => ({ ...current, quality_status: event.target.value || null, offset: 0 }))}>
            <option value="">Любой</option>
            <option value="validated">validated</option>
            <option value="warning">warning</option>
            <option value="failed">failed</option>
            <option value="unsupported">unsupported</option>
          </select>
        </label>
      </div>
      <ToggleGroup title="Доски" values={BOARD_TEXTURES} selected={filters.board_tags} onToggle={(value) => toggleList("board_tags", value)} />
      <ToggleGroup title="Руки героя" values={HERO_BUCKETS} selected={filters.hero_tags} onToggle={(value) => toggleList("hero_tags", value)} />
      <ToggleGroup title="Runouts" values={RUNOUT_TEXTURES} selected={filters.runout_tags} onToggle={(value) => toggleList("runout_tags", value)} />
      <ToggleGroup title="Линии" values={actionLineTags} selected={filters.action_line_tags} onToggle={(value) => toggleList("action_line_tags", value)} />
      <ToggleGroup title="Range profiles" values={rangeProfiles.map((profile) => profile.profile_id)} selected={filters.range_profile_ids} onToggle={(value) => toggleList("range_profile_ids", value)} />
      {result && (
        <div className="preview-block">
          <strong>Найдено: {result.total_count}</strong>
          <div className="library-list">
            {result.items.map((item) => <SolutionRow key={`${item.pack_id}-${item.spot_id}-${item.solution_id ?? "none"}`} item={item} onOpen={onOpen} />)}
            {result.items.length === 0 && <p className="muted">Ничего не найдено.</p>}
          </div>
        </div>
      )}
    </section>
  );
}

function SolutionRow({ item, onOpen }: { item: SolutionLibrarySearchItem; onOpen: (item: SolutionLibrarySearchItem) => void }) {
  return (
    <div className="library-item preview-item">
      <strong>{item.board_cards.join(" ")} / {item.hero_cards.join(" ")}</strong>
      <span>{item.position_family}, {item.street}, {item.status}</span>
      <span>{item.node_path ?? "node: -"}</span>
      <span>{item.range_profile_name ?? item.range_profile ?? "range: -"}</span>
      <span>{item.recommended_action ? `${item.recommended_action} / EV ${formatNumber(item.best_ev_bb)} / ${formatNumber(item.recommended_frequency_percent)}%` : "Решение еще не сохранено"}</span>
      <span>{item.quality_status ?? "quality: -"} {item.ev_source ? ` / ${item.ev_source}` : ""}</span>
      <span>{item.solver_kind ?? "solver: -"} {item.is_real_solver ? "/ real" : item.is_demo_solver ? "/ demo" : ""}</span>
      <button className="secondary-button" type="button" onClick={() => onOpen(item)}>
        Открыть
      </button>
    </div>
  );
}

function ToggleGroup({ title, values, selected, onToggle }: { title: string; values: string[]; selected: string[]; onToggle: (value: string) => void }) {
  if (values.length === 0) return null;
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

function formatNumber(value?: number | null) {
  return typeof value === "number" ? value.toFixed(2) : "-";
}
