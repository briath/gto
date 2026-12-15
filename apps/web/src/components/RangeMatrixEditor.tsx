import { useMemo, useState } from "react";

import { MATRIX_RANKS, matrixHand, parseRangeString, rangeMatrixToString, rangeWeightClass } from "../utils/range";
import type { RangeMatrix } from "../utils/range";

interface RangeMatrixEditorProps {
  ipRange: string;
  oopRange: string;
  onIpRangeChange: (range: string) => void;
  onOopRangeChange: (range: string) => void;
}

const WEIGHT_CYCLE = [0, 1, 0.75, 0.5, 0.25];
const QUICK_WEIGHTS = [1, 0.75, 0.5, 0.25, 0];

export function RangeMatrixEditor({ ipRange, oopRange, onIpRangeChange, onOopRangeChange }: RangeMatrixEditorProps) {
  const [activeRange, setActiveRange] = useState<"ip" | "oop">("ip");
  const [paintWeight, setPaintWeight] = useState(1);
  const range = activeRange === "ip" ? ipRange : oopRange;
  const onChange = activeRange === "ip" ? onIpRangeChange : onOopRangeChange;

  const parsed = useMemo<{ matrix: RangeMatrix; error: string | null }>(() => {
    try {
      return { matrix: parseRangeString(range), error: null };
    } catch (error) {
      return { matrix: {}, error: error instanceof Error ? error.message : "Некорректный range" };
    }
  }, [range]);

  function updateHand(hand: string, nextWeight: number) {
    const nextMatrix = { ...parsed.matrix };
    if (nextWeight <= 0) {
      delete nextMatrix[hand];
    } else {
      nextMatrix[hand] = nextWeight;
    }
    onChange(rangeMatrixToString(nextMatrix));
  }

  function cycleHand(hand: string) {
    const current = parsed.matrix[hand] ?? 0;
    const index = WEIGHT_CYCLE.indexOf(current);
    updateHand(hand, WEIGHT_CYCLE[(index + 1) % WEIGHT_CYCLE.length]);
  }

  return (
    <div className="range-matrix-shell">
      <div className="range-tabs">
        <button className={activeRange === "ip" ? "is-active" : ""} type="button" onClick={() => setActiveRange("ip")}>
          IP
        </button>
        <button className={activeRange === "oop" ? "is-active" : ""} type="button" onClick={() => setActiveRange("oop")}>
          OOP
        </button>
      </div>

      <div className="range-toolbar">
        {QUICK_WEIGHTS.map((weight) => (
          <button
            className={paintWeight === weight ? "is-active" : ""}
            key={weight}
            type="button"
            onClick={() => setPaintWeight(weight)}
          >
            {Math.round(weight * 100)}%
          </button>
        ))}
      </div>

      {parsed.error && <div className="range-error">{parsed.error}</div>}

      <div className="range-matrix-grid">
        {MATRIX_RANKS.map((_, row) =>
          MATRIX_RANKS.map((__, column) => {
            const hand = matrixHand(row, column);
            const weight = parsed.matrix[hand] ?? 0;
            return (
              <button
                className={`range-cell ${rangeWeightClass(weight)}`}
                key={hand}
                type="button"
                title={`${hand} ${Math.round(weight * 100)}%`}
                onClick={() => cycleHand(hand)}
                onContextMenu={(event) => {
                  event.preventDefault();
                  updateHand(hand, paintWeight);
                }}
              >
                <strong>{hand}</strong>
                <span>{weight > 0 ? `${Math.round(weight * 100)}%` : ""}</span>
              </button>
            );
          }),
        )}
      </div>
    </div>
  );
}
