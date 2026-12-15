from __future__ import annotations

import hashlib
import json
import math
import sys


def stable_noise(seed: str) -> float:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    value = int(digest[:10], 16)
    return (value / float(0xFFFFFFFFFF) - 0.5) * 0.18


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: fake_solver.py <solver-input-json>", file=sys.stderr)
        return 2

    with open(sys.argv[1], "r", encoding="utf-8") as handle:
        solver_input = json.load(handle)

    pot = max(float(solver_input["pot_size"]), 1.0)
    amount_to_call = float(solver_input["amount_to_call"])
    seed = json.dumps(solver_input, sort_keys=True)

    if amount_to_call > 0:
        actions = [
            ("fold", 0.0, -amount_to_call / pot),
            ("call", amount_to_call, 0.08),
            ("raise", max(float(solver_input["current_bet"]) * 2.5, amount_to_call * 3), 0.16),
            ("all_in", float(solver_input["effective_stack"]), -0.12),
        ]
    else:
        actions = [
            ("check", 0.0, 0.06),
            ("bet", pot * 0.33, 0.24),
            ("bet", pot * 0.75, 0.18),
            ("all_in", float(solver_input["effective_stack"]), -0.18),
        ]

    evs = []
    for index, (action, amount, base_ev) in enumerate(actions):
        evs.append(base_ev + stable_noise(f"{seed}:{index}:{action}:{amount}"))
    best = max(evs)
    exp_values = [math.exp((ev - best) * 3.2) for ev in evs]
    exp_sum = sum(exp_values) or 1.0

    output_actions = []
    for (action, amount, _), ev, exp_value in zip(actions, evs, exp_values):
        output_actions.append(
            {
                "action": action,
                "amount": round(amount, 4),
                "ev_bb": round(ev, 4),
                "frequency": round((exp_value / exp_sum) * 100.0, 2),
            }
        )

    print(json.dumps({"node_id": "root", "actions": output_actions}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

