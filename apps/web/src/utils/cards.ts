export const RANKS = ["A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2"];
export const SUITS = ["s", "h", "d", "c"];

export const FULL_DECK = RANKS.flatMap((rank) => SUITS.map((suit) => `${rank}${suit}`));

export function cardLabel(card: string): string {
  const suit = card.slice(1);
  const suitSymbol: Record<string, string> = {
    s: "♠",
    h: "♥",
    d: "♦",
    c: "♣",
  };
  return `${card[0]}${suitSymbol[suit] ?? suit}`;
}

export function cardClassName(card: string): string {
  const suit = card.slice(1);
  return suit === "h" || suit === "d" ? "card-button card-red" : "card-button";
}

