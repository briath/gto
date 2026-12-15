from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class SolverCapability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    can_solve: bool
    reason: Optional[str] = None
    solver_name: str
    supported_scope: Dict[str, object]


class SolverPlayer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seat: int
    position: str
    stack: float
    role: str


class SolverBetTree(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bet_sizes: List[float]
    raise_sizes: List[float]
    all_in_enabled: bool = True
    allin_threshold: Optional[float] = None


class SolverInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    game: str = "NLHE"
    mode: str = "chipEV"
    street: str
    board_cards: List[str]
    hero_cards: List[str]
    pot_size: float
    effective_stack: float
    current_bet: float
    amount_to_call: float
    players: List[SolverPlayer]
    ranges: Dict[str, str]
    bet_tree: SolverBetTree
    accuracy: float = 0.01
    max_iteration: int = 100
    threads: int = 4
    dump_rounds: int = 1
