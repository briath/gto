import { FULL_DECK, cardClassName, cardLabel } from "../utils/cards";

interface CardPickerProps {
  title: string;
  selectedCards: string[];
  blockedCards: string[];
  maxCards: number;
  onChange: (cards: string[]) => void;
}

export function CardPicker({ title, selectedCards, blockedCards, maxCards, onChange }: CardPickerProps) {
  const selectedSet = new Set(selectedCards);
  const blockedSet = new Set(blockedCards);

  function toggleCard(card: string) {
    if (selectedSet.has(card)) {
      onChange(selectedCards.filter((selected) => selected !== card));
      return;
    }

    if (selectedCards.length >= maxCards || blockedSet.has(card)) {
      return;
    }

    onChange([...selectedCards, card]);
  }

  return (
    <section className="panel">
      <div className="panel-header">
        <h2>{title}</h2>
        <button className="ghost-button" type="button" onClick={() => onChange([])}>
          Очистить
        </button>
      </div>
      <div className="selected-row">
        {selectedCards.length === 0 ? (
          <span className="muted">Карты не выбраны</span>
        ) : (
          selectedCards.map((card) => (
            <span className="selected-card" key={card}>
              {cardLabel(card)}
            </span>
          ))
        )}
        <span className="counter">
          {selectedCards.length}/{maxCards}
        </span>
      </div>
      <div className="deck-grid">
        {FULL_DECK.map((card) => {
          const selected = selectedSet.has(card);
          const blocked = blockedSet.has(card);
          return (
            <button
              key={card}
              type="button"
              className={`${cardClassName(card)} ${selected ? "is-selected" : ""}`}
              disabled={!selected && blocked}
              title={blocked ? "Карта уже выбрана в другом блоке" : card}
              onClick={() => toggleCard(card)}
            >
              {cardLabel(card)}
            </button>
          );
        })}
      </div>
    </section>
  );
}
