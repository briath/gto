export type RangeMatrix = Record<string, number>;

export const MATRIX_RANKS = ["A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2"];

const RANGE_TOKEN_RE = /^([2-9TJQKA]{2})([so])?(?::(0(?:\.\d+)?|1(?:\.0+)?))?$/;

export function matrixHand(row: number, column: number): string {
  const rowRank = MATRIX_RANKS[row];
  const columnRank = MATRIX_RANKS[column];
  if (row === column) return `${rowRank}${columnRank}`;
  if (row < column) return `${rowRank}${columnRank}s`;
  return `${columnRank}${rowRank}o`;
}

export function parseRangeString(range: string): RangeMatrix {
  const matrix: RangeMatrix = {};
  const tokens = range
    .split(",")
    .map((token) => token.trim())
    .filter(Boolean);
  for (const token of tokens) {
    if (token.includes("+")) throw new Error(`Shorthand пока не поддерживается: ${token}`);
    const match = RANGE_TOKEN_RE.exec(token);
    if (!match) throw new Error(`Некорректная рука: ${token}`);
    const [, ranks, suitedness, weightRaw] = match;
    const hand = canonicalHand(ranks, suitedness);
    matrix[hand] = weightRaw === undefined ? 1 : Number(weightRaw);
  }
  return matrix;
}

export function rangeMatrixToString(matrix: RangeMatrix): string {
  return allMatrixHands()
    .filter((hand) => (matrix[hand] ?? 0) > 0)
    .map((hand) => formatHandWeight(hand, matrix[hand]))
    .join(",");
}

export function allMatrixHands(): string[] {
  const hands: string[] = [];
  for (let row = 0; row < MATRIX_RANKS.length; row += 1) {
    hands.push(matrixHand(row, row));
  }
  for (let high = 0; high < MATRIX_RANKS.length; high += 1) {
    for (let low = high + 1; low < MATRIX_RANKS.length; low += 1) {
      hands.push(`${MATRIX_RANKS[high]}${MATRIX_RANKS[low]}s`);
      hands.push(`${MATRIX_RANKS[high]}${MATRIX_RANKS[low]}o`);
    }
  }
  return hands;
}

export function rangeWeightClass(weight: number): string {
  if (weight >= 0.99) return "weight-100";
  if (weight >= 0.74) return "weight-75";
  if (weight >= 0.49) return "weight-50";
  if (weight > 0) return "weight-25";
  return "weight-0";
}

function canonicalHand(ranks: string, suitedness?: string): string {
  const [first, second] = ranks.split("");
  if (first === second) {
    if (suitedness) throw new Error(`Пара не может быть suited/offsuited: ${ranks}${suitedness}`);
    return ranks;
  }
  const sorted = [first, second].sort((a, b) => MATRIX_RANKS.indexOf(a) - MATRIX_RANKS.indexOf(b));
  return `${sorted[0]}${sorted[1]}${suitedness ?? ""}`;
}

function formatHandWeight(hand: string, weight: number): string {
  const normalized = Number(weight.toFixed(2));
  if (normalized >= 1) return hand;
  return `${hand}:${normalized}`;
}
