import argparse
import json
import os
import statistics

from mystery_battle.agents import BountyHunterAgent, LinearMysteryAgent, RandomAgent, TightAgent
from mystery_battle.config import MysteryBattleConfig, describe_config
from mystery_battle.simulator import MysteryBattleSimulator


def evaluate(agent, config, episodes, seed):
    villains = [TightAgent(), BountyHunterAgent(), RandomAgent()]
    results = []
    for i in range(episodes):
        sim = MysteryBattleSimulator(config=config, hero_agent=agent, villain_agents=villains, seed=seed + i)
        results.append(sim.run())
    roi = statistics.mean(r.hero_profit for r in results) / config.buyin
    final_rate = statistics.mean(1.0 if r.reached_final else 0.0 for r in results)
    top3_rate = statistics.mean(1.0 if r.hero_place <= 3 else 0.0 for r in results)
    avg_bounties = statistics.mean(r.hero_bounties for r in results)
    return {
        "roi": roi,
        "profit": statistics.mean(r.hero_profit for r in results),
        "final_rate": final_rate,
        "top3_rate": top3_rate,
        "avg_bounties": avg_bounties,
    }


def train(config, generations, population, episodes, seed):
    best = LinearMysteryAgent.seed("mystery_linear")
    best_score = evaluate(best, config, episodes, seed)["roi"]
    print("Initial:", best_score, best.weights)

    for gen in range(1, generations + 1):
        candidates = [best] + [best.mutated(__import__("random").Random(seed + gen * 1000 + i)) for i in range(population - 1)]
        scored = []
        for idx, candidate in enumerate(candidates):
            metrics = evaluate(candidate, config, episodes, seed + gen * 10000 + idx * 100)
            scored.append((metrics["roi"], metrics, candidate))
        scored.sort(key=lambda item: item[0], reverse=True)
        best_score, metrics, best = scored[0]
        print(
            f"Gen {gen:03d}: roi={metrics['roi']:.3f} profit=${metrics['profit']:.4f} "
            f"final={metrics['final_rate']:.3f} top3={metrics['top3_rate']:.3f} "
            f"bounties={metrics['avg_bounties']:.3f}"
        )
    print("Best weights:", best.weights)
    return best


def parse_args():
    parser = argparse.ArgumentParser(description="Train a simple offline Mystery Battle strategy model.")
    parser.add_argument("--buyin", type=float, default=1.0)
    parser.add_argument("--generations", type=int, default=10)
    parser.add_argument("--population", type=int, default=12)
    parser.add_argument("--episodes", type=int, default=80)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--out", default=".\\data\\mystery_battle\\latest_weights.json")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    cfg = MysteryBattleConfig(buyin=args.buyin)
    print("Mystery Battle config:")
    for line in describe_config(cfg):
        print(" ", line)
    best = train(cfg, generations=args.generations, population=args.population, episodes=args.episodes, seed=args.seed)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(
            {
                "buyin": args.buyin,
                "weights": best.weights,
                "config": {
                    "players": cfg.players,
                    "starting_stack": cfg.starting_stack,
                    "starting_big_blind": cfg.starting_big_blind,
                    "rush_duration_s": cfg.rush_duration_s,
                    "level_duration_s": cfg.level_duration_s,
                    "average_mystery_bounty": cfg.average_mystery_bounty,
                },
            },
            f,
            indent=2,
        )
    print("Saved:", args.out)
