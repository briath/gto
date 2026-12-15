from __future__ import annotations

import json
import sys

from app.models.schemas import PokerSituation
from app.solvers.config import binary_found, get_solver_config
from app.solvers.texas_solver import TexasSolverAdapter


def _sample_situation() -> PokerSituation:
    return PokerSituation.model_validate(
        {
            "hero_cards": ["As", "Qs"],
            "board_cards": ["Qh", "7s", "3d"],
            "players": [
                {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
                {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
            ],
            "hero_seat": 0,
            "acting_seat": 0,
            "button_seat": 0,
            "small_blind": 0.5,
            "big_blind": 1.0,
            "ante": 0.0,
            "pot_size": 6.5,
            "current_bet": 0.0,
            "street": "flop",
            "action_history": [
                {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}
            ],
        }
    )


def main() -> int:
    config = get_solver_config()
    if not config.real_solver_enabled or config.solver_kind != "texas_solver":
        print("TexasSolver smoke skipped: REAL_SOLVER_ENABLED=true and REAL_SOLVER_KIND=texas_solver are required.")
        return 0
    if not binary_found(config):
        print("TexasSolver smoke skipped: REAL_SOLVER_COMMAND does not point to an executable binary.")
        return 0

    adapter = TexasSolverAdapter(timeout_seconds=config.timeout_seconds)
    analysis = adapter.solve(_sample_situation())
    print(
        json.dumps(
            {
                "recommended_action": analysis.recommended_action.model_dump(mode="json"),
                "metadata": analysis.metadata,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
