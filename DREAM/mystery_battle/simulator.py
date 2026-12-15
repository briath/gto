from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

import random

from mystery_battle.agents import Agent, DecisionState
from mystery_battle.config import MysteryBattleConfig


@dataclass
class PlayerState:
    pid: int
    stack: int
    agent: Agent
    alive: bool = True
    bounties: int = 0
    prize: float = 0.0
    bounty_money: float = 0.0


@dataclass
class TournamentResult:
    hero_profit: float
    hero_place: int
    hero_bounties: int
    reached_final: bool
    hands_played: int
    finish_order: List[int] = field(default_factory=list)


class MysteryBattleSimulator:
    def __init__(self, config: MysteryBattleConfig, hero_agent: Agent, villain_agents: Iterable[Agent], seed: int = 0):
        self.config = config
        self.rng = random.Random(seed)
        villains = list(villain_agents)
        if not villains:
            raise ValueError("At least one villain agent is required.")
        self.players = [
            PlayerState(pid=0, stack=config.starting_stack, agent=hero_agent)
        ]
        for pid in range(1, config.players):
            self.players.append(PlayerState(pid=pid, stack=config.starting_stack, agent=villains[(pid - 1) % len(villains)]))
        self.second = 0
        self.hands_played = 0
        self.finish_order: List[int] = []
        self.reached_final = False

    def run(self) -> TournamentResult:
        while self._alive_count() > self.config.final_table_players and self.second < self.config.rush_duration_s:
            self._play_rush_hand()

        if self._alive_count() > self.config.final_table_players:
            self._run_shootout()

        self.reached_final = self._player(0).alive

        while self._alive_count() > 1:
            self._play_final_hand()

        winner = self._alive_players()[0]
        self.finish_order.insert(0, winner.pid)
        self._award_prizes()
        hero = self._player(0)
        place = self.finish_order.index(0) + 1 if 0 in self.finish_order else self.config.players
        return TournamentResult(
            hero_profit=hero.prize + hero.bounty_money - self.config.buyin,
            hero_place=place,
            hero_bounties=hero.bounties,
            reached_final=self.reached_final,
            hands_played=self.hands_played,
            finish_order=list(self.finish_order),
        )

    def _play_rush_hand(self) -> None:
        active = self._sample_table(max_seats=self.config.rush_table_size)
        self._play_abstract_hand(active=active, stage="rush")
        self.second += self.config.hand_duration_s

    def _play_final_hand(self) -> None:
        self._play_abstract_hand(active=self._alive_players(), stage="final")
        self.second += self.config.hand_duration_s

    def _play_abstract_hand(self, active: List[PlayerState], stage: str) -> None:
        if len(active) < 2:
            return
        self.hands_played += 1
        sb, bb = self.config.blind_at_second(self.second)
        active = sorted(active, key=lambda p: p.pid)
        sb_player = active[self.hands_played % len(active)]
        bb_player = active[(self.hands_played + 1) % len(active)]
        pot = self._post_blind(sb_player, sb) + self._post_blind(bb_player, bb)
        committed: Dict[int, int] = {sb_player.pid: min(sb, sb_player.stack + min(sb, 0)), bb_player.pid: min(bb, bb_player.stack + min(bb, 0))}
        contenders: List[PlayerState] = [bb_player]
        raiser: Optional[PlayerState] = None

        strengths = {p.pid: self.rng.random() for p in active if p.alive}
        stacks_sorted = sorted(self._alive_players(), key=lambda p: p.stack, reverse=True)
        ranks = {p.pid: i + 1 for i, p in enumerate(stacks_sorted)}

        for p in active:
            if not p.alive or p.stack <= 0:
                continue
            to_call = max(0, bb - committed.get(p.pid, 0))
            max_villain_stack = max((v.stack for v in active if v.pid != p.pid and v.alive), default=0)
            state = DecisionState(
                stage=stage,
                players_left=self._alive_count(),
                hero_stack=p.stack,
                max_stack=max(v.stack for v in self._alive_players()),
                min_stack=min(v.stack for v in self._alive_players()),
                rank_by_stack=ranks[p.pid],
                big_blind=bb,
                pot=pot,
                to_call=to_call,
                hand_strength=strengths[p.pid],
                time_left_s=max(0, self.config.rush_duration_s - self.second),
                covers_villain=p.stack > max_villain_stack,
                bounty_ev=self.config.average_mystery_bounty if stage == "final" else 0.0,
            )
            action = p.agent.act(state, self.rng)
            if action == "fold" and to_call > 0:
                continue
            if action == "allin":
                amount = p.stack
                p.stack = 0
                pot += amount
                contenders.append(p)
                raiser = p
            elif action == "raise":
                amount = min(p.stack, max(bb * 2, pot))
                p.stack -= amount
                pot += amount
                contenders.append(p)
                raiser = p
            else:
                amount = min(p.stack, to_call)
                p.stack -= amount
                pot += amount
                contenders.append(p)

        contenders = [p for p in dict((p.pid, p) for p in contenders).values() if p.alive]
        if not contenders:
            return
        winner = max(contenders, key=lambda p: strengths.get(p.pid, 0.0) + self.rng.random() * 0.08)
        winner.stack += pot

        for p in list(contenders):
            if p.pid != winner.pid and p.stack <= 0:
                self._eliminate(p, killer=winner if stage == "final" else None)

        if raiser and raiser.alive and raiser.stack <= 0 and raiser.pid != winner.pid:
            self._eliminate(raiser, killer=winner if stage == "final" else None)

    def _run_shootout(self) -> None:
        alive = sorted(self._alive_players(), key=lambda p: p.stack, reverse=True)
        qualifiers = set(p.pid for p in alive[: self.config.rush_auto_qualifiers])
        shooters = [p for p in alive if p.pid not in qualifiers]
        if not shooters:
            return
        total = sum(max(1, p.stack) for p in shooters)
        roll = self.rng.uniform(0, total)
        acc = 0.0
        winner = shooters[-1]
        for p in shooters:
            acc += max(1, p.stack)
            if roll <= acc:
                winner = p
                break
        for p in shooters:
            if p.pid != winner.pid:
                self._eliminate(p, killer=None)

    def _award_prizes(self) -> None:
        for place, prize in enumerate(self.config.prizes, start=1):
            if len(self.finish_order) >= place:
                self._player(self.finish_order[place - 1]).prize += prize

    def _post_blind(self, player: PlayerState, blind: int) -> int:
        amount = min(player.stack, blind)
        player.stack -= amount
        if player.stack <= 0:
            player.stack = 0
        return amount

    def _eliminate(self, player: PlayerState, killer: Optional[PlayerState]) -> None:
        if not player.alive:
            return
        player.alive = False
        player.stack = 0
        self.finish_order.insert(0, player.pid)
        if killer is not None and killer.pid != player.pid:
            killer.bounties += 1
            killer.bounty_money += self.config.average_mystery_bounty

    def _alive_players(self) -> List[PlayerState]:
        return [p for p in self.players if p.alive]

    def _alive_count(self) -> int:
        return len(self._alive_players())

    def _sample_table(self, max_seats: int) -> List[PlayerState]:
        alive = self._alive_players()
        if len(alive) <= max_seats:
            return alive
        if self._player(0).alive and self.rng.random() < 0.65:
            others = [p for p in alive if p.pid != 0]
            return [self._player(0)] + self.rng.sample(others, max_seats - 1)
        return self.rng.sample(alive, max_seats)

    def _player(self, pid: int) -> PlayerState:
        return self.players[pid]

