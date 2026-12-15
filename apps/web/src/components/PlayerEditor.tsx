import type { Player } from "../api/types";

const POSITION_OPTIONS = ["BTN", "SB", "BB", "UTG", "HJ", "CO"];

interface PlayerEditorProps {
  players: Player[];
  heroSeat: number;
  actingSeat: number | null | undefined;
  buttonSeat: number;
  onPlayersChange: (players: Player[]) => void;
  onHeroSeatChange: (seat: number) => void;
  onActingSeatChange: (seat: number) => void;
  onButtonSeatChange: (seat: number) => void;
}

export function PlayerEditor({
  players,
  heroSeat,
  actingSeat,
  buttonSeat,
  onPlayersChange,
  onHeroSeatChange,
  onActingSeatChange,
  onButtonSeatChange,
}: PlayerEditorProps) {
  function updatePlayer(seat: number, patch: Partial<Player>) {
    onPlayersChange(players.map((player) => (player.seat === seat ? { ...player, ...patch } : player)));
  }

  const activePlayers = players.filter((player) => player.is_active);

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>Игроки</h2>
        <span className="muted">Активных: {activePlayers.length}</span>
      </div>

      <div className="seat-selectors">
        <label>
          Герой
          <select value={heroSeat} onChange={(event) => onHeroSeatChange(Number(event.target.value))}>
            {players.map((player) => (
              <option key={player.seat} value={player.seat}>
                Место {player.seat}
              </option>
            ))}
          </select>
        </label>
        <label>
          Ходит
          <select value={actingSeat ?? heroSeat} onChange={(event) => onActingSeatChange(Number(event.target.value))}>
            {players.map((player) => (
              <option key={player.seat} value={player.seat}>
                Место {player.seat}
              </option>
            ))}
          </select>
        </label>
        <label>
          Баттон
          <select value={buttonSeat} onChange={(event) => onButtonSeatChange(Number(event.target.value))}>
            {players.map((player) => (
              <option key={player.seat} value={player.seat}>
                Место {player.seat}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="players-grid">
        <div className="players-heading">Место</div>
        <div className="players-heading">Активен</div>
        <div className="players-heading">Позиция</div>
        <div className="players-heading">Стек</div>
        {players.map((player) => (
          <div className="player-row" key={player.seat}>
            <strong>Место {player.seat}</strong>
            <label className="toggle-label">
              <input
                type="checkbox"
                checked={player.is_active}
                onChange={(event) => updatePlayer(player.seat, { is_active: event.target.checked })}
              />
            </label>
            <select
              value={player.position ?? ""}
              onChange={(event) => updatePlayer(player.seat, { position: event.target.value })}
            >
              {POSITION_OPTIONS.map((position) => (
                <option key={position} value={position}>
                  {position}
                </option>
              ))}
            </select>
            <input
              type="number"
              min="0"
              step="0.25"
              value={player.stack}
              onChange={(event) => updatePlayer(player.seat, { stack: Number(event.target.value) || 0 })}
            />
          </div>
        ))}
      </div>
    </section>
  );
}
