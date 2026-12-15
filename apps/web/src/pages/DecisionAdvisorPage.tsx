import { useEffect, useState } from "react";

import { getDecisionAdvice, listDecisionInboxItems, listRecentDecisionAdvisorEvents, parseDecisionSituation, sendDecisionInboxItem } from "../api/client";
import type { DecisionAdvisorHistoryResponse, DecisionResponse, PokerSituation, SituationInboxHistoryResponse, SituationInboxItem, SituationParseResponse, Street } from "../api/types";
import { KbBreadcrumbs } from "../components/KbBreadcrumbs";
import { defaultSolverSettings } from "../presets";
import { getOperatorLabel } from "../utils/operator";

type AdvisorForm = {
  heroCards: string;
  boardCards: string;
  heroPosition: string;
  villainPosition: string;
  street: Street;
  heroStack: number;
  villainStack: number;
  pot: number;
  toCall: number;
  tournamentStage: string;
  rawActionHistory: string;
  allowSimilar: boolean;
  autoQueue: boolean;
  allowFallback: boolean;
  actor: string;
};

const DRAFT_STORAGE_KEY = "pokerbot.decisionAdvisor.quickText";
const defaultQuickText = "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check, hero to act.";
const defaultInboxRef = `local_${Date.now()}`;

const initialForm: AdvisorForm = {
  heroCards: "Ah Kh",
  boardCards: "As 7d 2c",
  heroPosition: "BTN",
  villainPosition: "BB",
  street: "flop",
  heroStack: 42,
  villainStack: 38,
  pot: 6.5,
  toCall: 0,
  tournamentStage: "early",
  rawActionHistory: "BTN open 2.5bb; BB call; flop BB check",
  allowSimilar: true,
  autoQueue: true,
  allowFallback: false,
  actor: getOperatorLabel(),
};

export function DecisionAdvisorPage() {
  const [form, setForm] = useState<AdvisorForm>(initialForm);
  const [quickText, setQuickText] = useState(() => loadDraftText());
  const [parsed, setParsed] = useState<SituationParseResponse | null>(null);
  const [inbox, setInbox] = useState<SituationInboxHistoryResponse | null>(null);
  const [inboxSource, setInboxSource] = useState("manual_test");
  const [inboxRef, setInboxRef] = useState(defaultInboxRef);
  const [inboxAutoParse, setInboxAutoParse] = useState(true);
  const [result, setResult] = useState<DecisionResponse | null>(null);
  const [history, setHistory] = useState<DecisionAdvisorHistoryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isParsing, setIsParsing] = useState(false);
  const [isInboxBusy, setIsInboxBusy] = useState(false);

  async function parseQuickText() {
    setIsParsing(true);
    setError(null);
    try {
      const response = await parseDecisionSituation({
        text: quickText,
        actor: form.actor,
        save_draft: true,
        defaults: {
          hero_position: form.heroPosition,
          villain_position: form.villainPosition,
          hero_stack: form.heroStack,
          villain_stack: form.villainStack,
          pot_size: form.pot,
          to_call: form.toCall,
          street: form.street,
          big_blind: 1,
          small_blind: 0.5,
          ante: 0,
          tournament_stage: form.tournamentStage,
        },
      });
      setParsed(response);
      saveDraftText(quickText);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось разобрать текст ситуации.");
    } finally {
      setIsParsing(false);
    }
  }

  function applyParsedSituation() {
    if (!parsed?.situation) return;
    setForm((current) => ({ ...current, ...formFromSituation(parsed.situation as PokerSituation, current) }));
  }

  function clearDraft() {
    setQuickText("");
    setParsed(null);
    saveDraftText("");
  }

  async function sendInbox() {
    setIsInboxBusy(true);
    setError(null);
    try {
      await sendDecisionInboxItem({
        source: inboxSource,
        source_ref: inboxRef || null,
        mode: "text",
        text: quickText,
        actor: form.actor,
        auto_parse: inboxAutoParse,
        defaults: {
          hero_position: form.heroPosition,
          villain_position: form.villainPosition,
          hero_stack: form.heroStack,
          villain_stack: form.villainStack,
          pot_size: form.pot,
          to_call: form.toCall,
          street: form.street,
          big_blind: 1,
          small_blind: 0.5,
          ante: 0,
          tournament_stage: form.tournamentStage,
        },
      });
      setInboxRef(`local_${Date.now()}`);
      await loadInbox();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Could not send inbox item.");
    } finally {
      setIsInboxBusy(false);
    }
  }

  async function loadInbox() {
    try {
      setInbox(await listDecisionInboxItems({ limit: 10, source: inboxSource || undefined }));
    } catch {
      setInbox(null);
    }
  }

  function openInboxItem(item: SituationInboxItem) {
    if (!item.situation) return;
    setForm((current) => ({ ...current, ...formFromSituation(item.situation as PokerSituation, current) }));
    setParsed(item.parse_result ?? null);
  }

  async function runAdvisor() {
    setIsLoading(true);
    setError(null);
    try {
      const situation = buildSituation(form);
      const response = await getDecisionAdvice({
        situation,
        settings: defaultSolverSettings,
        solver_kind: "texas_solver",
        solver_version: null,
        config_name: "decision-advisor",
        auto_queue: form.autoQueue,
        allow_mock_fallback: form.allowFallback,
        allow_similar: form.allowSimilar,
        queue_if_similar: form.autoQueue,
        min_similarity: 0.65,
        actor: form.actor,
        request_label: `${form.heroPosition} ${form.heroCards} ${form.street}`,
      });
      setResult(response);
      void loadHistory();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Не удалось получить рекомендацию.");
    } finally {
      setIsLoading(false);
    }
  }

  async function loadHistory() {
    try {
      setHistory(await listRecentDecisionAdvisorEvents({ limit: 10, actor: form.actor || undefined }));
    } catch {
      setHistory(null);
    }
  }

  useEffect(() => {
    void loadHistory();
    void loadInbox();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <main className="app-shell audit-detail-page">
      <header className="top-bar">
        <div>
          <KbBreadcrumbs items={[{ label: "Analyzer", href: "/" }, { label: "Decision Advisor" }]} />
          <h1>Совет по раздаче</h1>
          <p>Введи текущий спот, чтобы получить лучшее действие, EV, частоты и надежность ответа.</p>
        </div>
        <a className="secondary-button link-button" href="/">Назад к Analyzer</a>
      </header>

      {error && (
        <section className="panel job-error">
          <h2>Ошибка</h2>
          <p>{error}</p>
        </section>
      )}

      <section className="advisor-grid">
        <div className="input-stack">
          <section className="panel">
            <div className="panel-header">
              <h2>Быстрый ввод</h2>
              <div className="context-actions">
                <button className="secondary-button" type="button" disabled={isParsing} onClick={parseQuickText}>Разобрать текст</button>
                <button className="ghost-button" type="button" onClick={clearDraft}>Очистить</button>
              </div>
            </div>
            <label className="full-width-label">
              Текст ситуации
              <textarea value={quickText} onChange={(event) => { setQuickText(event.target.value); saveDraftText(event.target.value); }} />
            </label>
            {parsed && <ParsePreview parsed={parsed} onApply={applyParsedSituation} />}
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Situation Inbox</h2>
              <div className="context-actions">
                <button className="secondary-button" type="button" disabled={isInboxBusy} onClick={sendInbox}>Send test</button>
                <button className="ghost-button" type="button" disabled={isInboxBusy} onClick={loadInbox}>Refresh</button>
              </div>
            </div>
            <div className="form-grid">
              <TextField label="Source" value={inboxSource} onChange={setInboxSource} />
              <TextField label="Source ref" value={inboxRef} onChange={setInboxRef} />
              <label className="toggle-inline">Auto parse<input type="checkbox" checked={inboxAutoParse} onChange={(event) => setInboxAutoParse(event.target.checked)} /></label>
            </div>
            {inbox && <InboxList inbox={inbox} onOpen={openInboxItem} />}
          </section>

        <div className="panel">
          <div className="panel-header">
            <h2>Ситуация</h2>
            <button className="primary-button" type="button" disabled={isLoading} onClick={runAdvisor}>
              Получить рекомендацию
            </button>
          </div>
          <div className="form-grid">
            <TextField label="Карты героя" value={form.heroCards} onChange={(heroCards) => setForm((current) => ({ ...current, heroCards }))} />
            <TextField label="Карты борда" value={form.boardCards} onChange={(boardCards) => setForm((current) => ({ ...current, boardCards }))} />
            <label>
              Улица
              <select value={form.street} onChange={(event) => setForm((current) => ({ ...current, street: event.target.value as Street }))}>
                <option value="preflop">preflop</option>
                <option value="flop">flop</option>
                <option value="turn">turn</option>
                <option value="river">river</option>
              </select>
            </label>
            <TextField label="Позиция героя" value={form.heroPosition} onChange={(heroPosition) => setForm((current) => ({ ...current, heroPosition }))} />
            <TextField label="Позиция оппонента" value={form.villainPosition} onChange={(villainPosition) => setForm((current) => ({ ...current, villainPosition }))} />
            <NumberField label="Стек героя, bb" value={form.heroStack} onChange={(heroStack) => setForm((current) => ({ ...current, heroStack }))} />
            <NumberField label="Стек оппонента, bb" value={form.villainStack} onChange={(villainStack) => setForm((current) => ({ ...current, villainStack }))} />
            <NumberField label="Банк, bb" value={form.pot} onChange={(pot) => setForm((current) => ({ ...current, pot }))} />
            <NumberField label="Нужно доставить, bb" value={form.toCall} onChange={(toCall) => setForm((current) => ({ ...current, toCall }))} />
            <TextField label="Стадия турнира" value={form.tournamentStage} onChange={(tournamentStage) => setForm((current) => ({ ...current, tournamentStage }))} />
            <TextField label="Оператор" value={form.actor} onChange={(actor) => setForm((current) => ({ ...current, actor }))} />
          </div>
          <label className="full-width-label">
            История действий
            <textarea value={form.rawActionHistory} onChange={(event) => setForm((current) => ({ ...current, rawActionHistory: event.target.value }))} />
          </label>
          <div className="advisor-toggles">
            <label className="toggle-inline">Похожие споты<input type="checkbox" checked={form.allowSimilar} onChange={(event) => setForm((current) => ({ ...current, allowSimilar: event.target.checked }))} /></label>
            <label className="toggle-inline">Ставить exact в очередь<input type="checkbox" checked={form.autoQueue} onChange={(event) => setForm((current) => ({ ...current, autoQueue: event.target.checked }))} /></label>
            <label className="toggle-inline">Fallback без GTO<input type="checkbox" checked={form.allowFallback} onChange={(event) => setForm((current) => ({ ...current, allowFallback: event.target.checked }))} /></label>
          </div>
        </div>
        </div>

        <div className="result-stack">
          {result ? <AdvisorResult result={result} /> : <section className="panel"><h2>Результат</h2><p className="muted">Заполни ситуацию и нажми кнопку рекомендации.</p></section>}
          {history && <AdvisorHistory history={history} />}
        </div>
      </section>
    </main>
  );
}

function parseConfidenceLabel(value: SituationParseResponse["confidence_level"]): string {
  if (value === "high") return "High";
  if (value === "medium") return "Medium";
  if (value === "low") return "Low";
  return "Invalid";
}

function formatParsed(value: unknown): string {
  if (Array.isArray(value)) return value.join(" ") || "-";
  if (typeof value === "string" || typeof value === "number") return String(value);
  return "-";
}

function loadDraftText(): string {
  try {
    return window.localStorage.getItem(DRAFT_STORAGE_KEY) ?? defaultQuickText;
  } catch {
    return defaultQuickText;
  }
}

function saveDraftText(value: string): void {
  try {
    if (value) {
      window.localStorage.setItem(DRAFT_STORAGE_KEY, value);
    } else {
      window.localStorage.removeItem(DRAFT_STORAGE_KEY);
    }
  } catch {
    // Local drafts are a convenience only.
  }
}

function AdvisorResult({ result }: { result: DecisionResponse }) {
  const best = result.best_action;
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Совет по раздаче</h2>
        <span className={`advisor-confidence confidence-${result.confidence_level}`}>{confidenceLabel(result.confidence_level)}</span>
      </div>
      <div className="metric-grid">
        <Metric label="Источник" value={result.source_label_ru} />
        <Metric label="Статус" value={result.status} />
        <Metric label="Уверенность" value={`${Math.round(result.confidence * 100)}%`} />
        <Metric label="Spot" value={result.spot_id ?? "-"} />
      </div>
      <p className="advisor-summary">{result.summary_ru}</p>
      {best ? (
        <>
          <div className="advisor-best-action">
            <span>Лучшее действие</span>
            <strong>{best.label}</strong>
            <small>EV {formatBb(best.ev_bb)} bb, частота {best.frequency_percent.toFixed(1)}%, отрыв {formatBb(best.ev_delta_from_best)} bb</small>
            <small>{best.summary_ru}</small>
          </div>
          <div className="advisor-action-list">
            {result.actions.map((action) => (
              <div className={action.is_minus_ev ? "advisor-action minus-action" : "advisor-action"} key={`${action.action_type}-${action.amount}-${action.label}`}>
                <strong>{action.label}</strong>
                <span>EV {formatBb(action.ev_bb)} bb</span>
                <span>{action.frequency_percent.toFixed(1)}%</span>
                <span>{actionLabel(action.category)}</span>
              </div>
            ))}
          </div>
        </>
      ) : (
        <p className="muted">Готового действия нет. Если spot поставлен в очередь, дождись solver job и пополни базу.</p>
      )}
      <p>{result.explanation_ru}</p>
      {result.warnings.length > 0 && <div className="advisor-warnings">{result.warnings.map((warning) => <span key={warning}>{warning}</span>)}</div>}
      {result.next_steps.length > 0 && <div className="advisor-next-steps">{result.next_steps.map((step) => <span key={step}>{step}</span>)}</div>}
    </section>
  );
}

function AdvisorHistory({ history }: { history: DecisionAdvisorHistoryResponse }) {
  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Последние запросы</h2>
        <span className="muted">{history.total_count}</span>
      </div>
      <div className="advisor-history-list">
        {history.events.length === 0 ? <span className="muted">Истории пока нет.</span> : history.events.map((event) => <span key={event.id}>{new Date(event.created_at).toLocaleString("ru-RU")} · {event.status} · {event.message}</span>)}
      </div>
    </section>
  );
}

function ParsePreview({ parsed, onApply }: { parsed: SituationParseResponse; onApply: () => void }) {
  return (
    <div className={parsed.valid ? "parse-preview parse-valid" : "parse-preview parse-invalid"}>
      <div className="panel-header">
        <h3>Parse preview</h3>
        <span className={`advisor-confidence confidence-${parsed.confidence_level === "invalid" ? "unavailable" : parsed.confidence_level}`}>
          {parseConfidenceLabel(parsed.confidence_level)} · {Math.round(parsed.confidence * 100)}%
        </span>
      </div>
      <div className="metric-grid">
        <Metric label="Hero" value={formatParsed(parsed.parsed_fields.hero_cards)} />
        <Metric label="Board" value={formatParsed(parsed.parsed_fields.board_cards)} />
        <Metric label="Street" value={String(parsed.parsed_fields.street ?? "-")} />
        <Metric label="Positions" value={`${parsed.parsed_fields.hero_position ?? "-"} vs ${parsed.parsed_fields.villain_position ?? "-"}`} />
        <Metric label="Stacks" value={`${parsed.parsed_fields.hero_stack ?? "-"} / ${parsed.parsed_fields.villain_stack ?? "-"} bb`} />
        <Metric label="Pot / call" value={`${parsed.parsed_fields.pot_size ?? "-"} / ${parsed.parsed_fields.to_call ?? 0} bb`} />
      </div>
      {parsed.missing_fields.length > 0 && <div className="advisor-warnings"><strong>Missing:</strong>{parsed.missing_fields.map((field) => <span key={field}>{field}</span>)}</div>}
      {parsed.warnings.length > 0 && <div className="advisor-warnings">{parsed.warnings.map((warning) => <span key={warning}>{warning}</span>)}</div>}
      {parsed.errors.length > 0 && <div className="advisor-warnings">{parsed.errors.map((error) => <span key={error}>{error}</span>)}</div>}
      <button className="primary-button" type="button" disabled={!parsed.situation} onClick={onApply}>Apply to form</button>
    </div>
  );
}

function InboxList({ inbox, onOpen }: { inbox: SituationInboxHistoryResponse; onOpen: (item: SituationInboxItem) => void }) {
  return (
    <div className="inbox-list">
      <div className="muted">Items: {inbox.total_count}</div>
      {inbox.items.length === 0 ? (
        <span className="muted">No inbox items yet.</span>
      ) : (
        inbox.items.map((item) => (
          <div className="inbox-item" key={item.inbox_id}>
            <div>
              <strong>{item.source}</strong>
              <span className="muted"> {item.source_ref || "no-ref"} · {item.status} · {new Date(item.created_at).toLocaleString("ru-RU")}</span>
            </div>
            <span>{item.situation ? `${item.situation.hero_cards.join(" ")} / ${item.situation.board_cards.join(" ")} / pot ${item.situation.pot_size}` : item.warnings.join(", ") || "-"}</span>
            {item.external_artifacts.length > 0 && <span className="muted">artifact: {formatArtifact(item.external_artifacts[0])}</span>}
            <button className="secondary-button" type="button" disabled={!item.situation} onClick={() => onOpen(item)}>Open in Advisor</button>
          </div>
        ))
      )}
    </div>
  );
}

function formatArtifact(value: Record<string, unknown>): string {
  const kind = typeof value.kind === "string" ? value.kind : "artifact";
  if (kind === "ocr_result" || kind === "region_ocr_result") {
    const provider = typeof value.provider === "string" ? value.provider : "ocr";
    const confidence = typeof value.confidence === "number" ? `${Math.round(value.confidence)}%` : "n/a";
    const text = typeof value.text === "string" ? value.text.slice(0, 80) : "";
    const regionId = typeof value.region_id === "string" ? `${value.region_id} ` : "";
    return `${regionId}${provider} OCR ${confidence}${text ? `: ${text}` : ""}`;
  }
  if (kind === "region_summary") {
    const profile = typeof value.region_profile === "string" ? value.region_profile : "default";
    const regions = value.regions && typeof value.regions === "object" ? Object.keys(value.regions).length : 0;
    return `regions ${profile}: ${regions}`;
  }
  if (kind === "region_capture") {
    const regionId = typeof value.region_id === "string" ? value.region_id : "region";
    const path = typeof value.path === "string" ? value.path : "";
    return path ? `${regionId} capture ${path}` : `${regionId} capture`;
  }
  const path = typeof value.path === "string" ? value.path : "";
  return path ? `${kind} ${path}` : kind;
}

function TextField({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label>{label}<input value={value} onChange={(event) => onChange(event.target.value)} /></label>;
}

function NumberField({ label, value, onChange }: { label: string; value: number; onChange: (value: number) => void }) {
  return <label>{label}<input min={0} step={0.25} type="number" value={value} onChange={(event) => onChange(Number(event.target.value))} /></label>;
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div className="metric-card"><span>{label}</span><strong>{value}</strong></div>;
}

function buildSituation(form: AdvisorForm): PokerSituation {
  const heroCards = parseCards(form.heroCards);
  const boardCards = form.street === "preflop" ? [] : parseCards(form.boardCards);
  const buttonSeat = form.heroPosition.toUpperCase() === "BTN" ? 0 : form.villainPosition.toUpperCase() === "BTN" ? 1 : 0;
  return {
    hero_cards: heroCards,
    board_cards: boardCards,
    players: [
      { seat: 0, stack: form.heroStack, is_active: true, position: form.heroPosition.trim() || "Hero" },
      { seat: 1, stack: form.villainStack, is_active: true, position: form.villainPosition.trim() || "Villain" },
    ],
    hero_seat: 0,
    acting_seat: 0,
    button_seat: buttonSeat,
    small_blind: 0.5,
    big_blind: 1,
    ante: 0,
    pot_size: form.pot,
    current_bet: form.toCall,
    street: form.street,
    action_history: form.street === "preflop" ? [] : [{ player_seat: 1, street: form.street, action_type: form.toCall > 0 ? "bet" : "check", amount: form.toCall }],
    tournament_context: {
      stage: form.tournamentStage,
      raw_action_history: form.rawActionHistory,
    },
  };
}

function formFromSituation(situation: PokerSituation, current: AdvisorForm): Partial<AdvisorForm> {
  const hero = situation.players.find((player) => player.seat === situation.hero_seat);
  const villain = situation.players.find((player) => player.seat !== situation.hero_seat && player.is_active);
  return {
    heroCards: situation.hero_cards.join(" "),
    boardCards: situation.board_cards.join(" "),
    heroPosition: hero?.position ?? current.heroPosition,
    villainPosition: villain?.position ?? current.villainPosition,
    street: situation.street,
    heroStack: hero?.stack ?? current.heroStack,
    villainStack: villain?.stack ?? current.villainStack,
    pot: situation.pot_size,
    toCall: situation.current_bet,
    tournamentStage: typeof situation.tournament_context?.stage === "string" ? situation.tournament_context.stage : current.tournamentStage,
    rawActionHistory: typeof situation.tournament_context?.raw_text === "string" ? situation.tournament_context.raw_text : current.rawActionHistory,
  };
}

function parseCards(value: string): string[] {
  return value.split(/[,\s]+/).map((card) => card.trim()).filter(Boolean);
}

function formatBb(value: number): string {
  return `${value >= 0 ? "+" : ""}${value.toFixed(2)}`;
}

function confidenceLabel(value: DecisionResponse["confidence_level"]): string {
  if (value === "high") return "Высокая";
  if (value === "medium") return "Средняя";
  if (value === "low") return "Низкая";
  return "Нет данных";
}

function actionLabel(value: DecisionResponse["actions"][number]["category"]): string {
  if (value === "best") return "Лучшее";
  if (value === "plus_ev") return "Плюсовое";
  if (value === "mixed") return "Микс";
  if (value === "minus_ev") return "Минусовое";
  return "Нет оценки";
}
