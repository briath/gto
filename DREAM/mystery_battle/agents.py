from dataclasses import dataclass
from typing import Dict, List, Protocol

import math
import random


Action = str
ACTIONS: List[Action] = ["fold", "call", "raise", "allin"]


@dataclass(frozen=True)
class DecisionState:
    stage: str
    players_left: int
    hero_stack: int
    max_stack: int
    min_stack: int
    rank_by_stack: int
    big_blind: int
    pot: int
    to_call: int
    hand_strength: float
    time_left_s: int
    covers_villain: bool
    bounty_ev: float

    @property
    def stack_bb(self) -> float:
        return self.hero_stack / max(1, self.big_blind)

    @property
    def pressure(self) -> float:
        if self.stage == "rush":
            return max(0.0, 1.0 - self.time_left_s / 600.0)
        return 0.0


class Agent(Protocol):
    name: str

    def act(self, state: DecisionState, rng: random.Random) -> Action:
        ...


class RandomAgent:
    name = "random"

    def act(self, state: DecisionState, rng: random.Random) -> Action:
        legal = ["call", "raise", "allin"] if state.to_call <= state.hero_stack else ["fold", "allin"]
        if state.to_call > 0:
            legal.append("fold")
        return rng.choice(legal)


class TightAgent:
    name = "tight"

    def act(self, state: DecisionState, rng: random.Random) -> Action:
        threshold = 0.72 if state.to_call > 0 else 0.58
        if state.hand_strength < threshold:
            return "fold" if state.to_call > 0 else "call"
        if state.hand_strength > 0.9 or state.stack_bb < 8:
            return "allin"
        return "raise"


class BountyHunterAgent:
    name = "bounty_hunter"

    def act(self, state: DecisionState, rng: random.Random) -> Action:
        threshold = 0.62
        if state.stage == "final" and state.covers_villain:
            threshold -= 0.12
        if state.hand_strength < threshold:
            return "fold" if state.to_call > 0 else "call"
        return "allin" if state.stack_bb < 14 or state.covers_villain else "raise"


@dataclass
class LinearMysteryAgent:
    name: str
    weights: Dict[str, float]
    epsilon: float = 0.03

    @classmethod
    def seed(cls, name: str = "linear") -> "LinearMysteryAgent":
        return cls(
            name=name,
            weights={
                "bias": -0.3,
                "hand": 2.4,
                "short_stack": 0.7,
                "rush_pressure": 0.6,
                "near_bubble_bad_rank": 0.5,
                "final_bounty": 0.9,
                "covers": 0.5,
                "to_call": -0.7,
            },
        )

    def act(self, state: DecisionState, rng: random.Random) -> Action:
        if rng.random() < self.epsilon:
            return rng.choice(ACTIONS)

        short_stack = max(0.0, (15.0 - state.stack_bb) / 15.0)
        bad_rank = 1.0 if state.stage == "rush" and state.rank_by_stack > 9 else 0.0
        final_bounty = 1.0 if state.stage == "final" and state.bounty_ev > 0 else 0.0
        covers = 1.0 if state.covers_villain else 0.0
        to_call_bb = state.to_call / max(1, state.big_blind)

        score = (
            self.weights["bias"]
            + self.weights["hand"] * state.hand_strength
            + self.weights["short_stack"] * short_stack
            + self.weights["rush_pressure"] * state.pressure
            + self.weights["near_bubble_bad_rank"] * bad_rank
            + self.weights["final_bounty"] * final_bounty
            + self.weights["covers"] * covers
            + self.weights["to_call"] * math.tanh(to_call_bb / 8.0)
        )

        if score > 2.2:
            return "allin"
        if score > 1.15:
            return "raise"
        if score > 0.3 or state.to_call == 0:
            return "call"
        return "fold"

    def mutated(self, rng: random.Random, scale: float = 0.15) -> "LinearMysteryAgent":
        return LinearMysteryAgent(
            name=self.name,
            weights={k: v + rng.gauss(0.0, scale) for k, v in self.weights.items()},
            epsilon=self.epsilon,
        )

