import type { ActionHistoryItem, ActionType, Player, Street } from "../api/types";
import { actionLabels, streetLabels } from "../utils/i18n";

const ACTION_TYPES: ActionType[] = ["post_ante", "post_blind", "fold", "check", "call", "bet", "raise", "all_in"];
const STREETS: Street[] = ["preflop", "flop", "turn", "river"];
const ZERO_AMOUNT_ACTIONS = new Set<ActionType>(["fold", "check"]);

interface ActionHistoryEditorProps {
  actions: ActionHistoryItem[];
  players: Player[];
  currentStreet: Street;
  onChange: (actions: ActionHistoryItem[]) => void;
}

export function ActionHistoryEditor({ actions, players, currentStreet, onChange }: ActionHistoryEditorProps) {
  const activePlayers = players.filter((player) => player.is_active);

  function addAction() {
    const player = activePlayers[0] ?? players[0];
    onChange([
      ...actions,
      {
        player_seat: player.seat,
        street: currentStreet,
        action_type: "check",
        amount: 0,
      },
    ]);
  }

  function updateAction(index: number, patch: Partial<ActionHistoryItem>) {
    onChange(
      actions.map((action, actionIndex) => {
        if (actionIndex !== index) return action;
        const next = { ...action, ...patch };
        if (patch.action_type && ZERO_AMOUNT_ACTIONS.has(patch.action_type)) {
          next.amount = 0;
        }
        return next;
      }),
    );
  }

  function removeAction(index: number) {
    onChange(actions.filter((_, actionIndex) => actionIndex !== index));
  }

  return (
    <section className="panel wide-panel">
      <div className="panel-header">
        <h2>История действий</h2>
        <div className="button-row">
          <button className="ghost-button" type="button" onClick={() => onChange([])}>
            Очистить
          </button>
          <button className="secondary-button" type="button" onClick={addAction}>
            Добавить действие
          </button>
        </div>
      </div>

      {actions.length === 0 ? (
        <p className="muted">История действий пока пустая.</p>
      ) : (
        <div className="action-table">
          <div className="table-heading">Улица</div>
          <div className="table-heading">Игрок</div>
          <div className="table-heading">Действие</div>
          <div className="table-heading">Сумма</div>
          <div className="table-heading">Удалить</div>
          {actions.map((action, index) => (
            <div className="action-row" key={`${action.player_seat}-${action.street}-${index}`}>
              <select value={action.street} onChange={(event) => updateAction(index, { street: event.target.value as Street })}>
                {STREETS.map((street) => (
                  <option key={street} value={street}>
                    {streetLabels[street]}
                  </option>
                ))}
              </select>
              <select
                value={action.player_seat}
                onChange={(event) => updateAction(index, { player_seat: Number(event.target.value) })}
              >
                {players.map((player) => (
                  <option key={player.seat} value={player.seat}>
                    Место {player.seat}
                  </option>
                ))}
              </select>
              <select
                value={action.action_type}
                onChange={(event) => updateAction(index, { action_type: event.target.value as ActionType })}
              >
                {ACTION_TYPES.map((type) => (
                  <option key={type} value={type}>
                    {actionLabels[type]}
                  </option>
                ))}
              </select>
              <input
                type="number"
                min="0"
                step="0.25"
                disabled={ZERO_AMOUNT_ACTIONS.has(action.action_type)}
                value={action.amount}
                onChange={(event) => updateAction(index, { amount: Number(event.target.value) || 0 })}
              />
              <button className="icon-button" type="button" onClick={() => removeAction(index)} title="Удалить действие">
                ×
              </button>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
