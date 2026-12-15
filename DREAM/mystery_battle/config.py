from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class MysteryBattleConfig:
    buyin: float
    players: int = 18
    final_table_players: int = 9
    rush_auto_qualifiers: int = 8
    starting_stack: int = 1000
    starting_big_blind: int = 20
    level_duration_s: int = 120
    rush_duration_s: int = 600
    hand_duration_s: int = 12
    rush_table_size: int = 6
    fee_fraction: float = 0.08
    paid_places: int = 3
    bet_fractions: Tuple[float, ...] = (0.5, 0.75, 1.0, 2.0, 100000.0)

    @property
    def prizes(self) -> Tuple[float, float, float]:
        return (4.0 * self.buyin, 3.0 * self.buyin, 2.0 * self.buyin)

    @property
    def average_mystery_bounty(self) -> float:
        prize_pool_after_fee = self.players * self.buyin * (1.0 - self.fee_fraction)
        bounty_pool = max(0.0, prize_pool_after_fee - sum(self.prizes))
        return bounty_pool / (self.final_table_players - 1)

    def blind_at_second(self, second: int) -> Tuple[int, int]:
        level = max(0, second // self.level_duration_s)
        bb = self.starting_big_blind * (2 ** level)
        return bb // 2, bb


BUYINS = (0.25, 1.0, 3.0, 10.0, 25.0)


def default_configs() -> Dict[float, MysteryBattleConfig]:
    return {buyin: MysteryBattleConfig(buyin=buyin) for buyin in BUYINS}


def describe_config(config: MysteryBattleConfig) -> List[str]:
    return [
        f"buyin=${config.buyin:g}",
        f"players={config.players}",
        f"start_stack={config.starting_stack}",
        f"start_bb={config.starting_big_blind}",
        f"rush_duration_s={config.rush_duration_s}",
        f"level_duration_s={config.level_duration_s}",
        f"prizes={config.prizes}",
        f"avg_bounty=${config.average_mystery_bounty:.4f}",
        f"bet_fractions={list(config.bet_fractions)}",
    ]

