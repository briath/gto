import argparse
import sys

sys.path.insert(0, ".")

from DREAM_and_DeepCFR.EvalAgentDeepCFR import EvalAgentDeepCFR
from DREAM_and_DeepCFR.TrainingProfile import TrainingProfile
from DREAM_and_DeepCFR.workers.driver.Driver import Driver
from PokerRL.game.games import LimitHoldem


def parse_args():
    parser = argparse.ArgumentParser(description="Train a DREAM agent on LimitHoldem.")
    parser.add_argument(
        "--preset",
        choices=("smoke", "starter", "medium"),
        default=None,
        help="Convenience preset. Explicit CLI values override the selected preset.",
    )
    parser.add_argument("--name", default="LIMIT_HOLDEM_DREAM_TRAIN", help="Run name used for logs and exported agents.")
    parser.add_argument("--iterations", type=int, default=None, help="Training iterations to run.")
    parser.add_argument("--export-every", type=int, default=None, help="Export EvalAgent every N iterations.")
    parser.add_argument("--checkpoint-every", type=int, default=None, help="Save checkpoint every N iterations.")
    parser.add_argument("--traversals", type=int, default=None, help="Traversals per player per iteration.")
    parser.add_argument("--adv-batches", type=int, default=None, help="Advantage network batches per player.")
    parser.add_argument("--baseline-batches", type=int, default=None, help="Baseline network batches per iteration.")
    parser.add_argument("--batch-size", type=int, default=None, help="Mini-batch size for training.")
    parser.add_argument(
        "--sampler",
        choices=("es", "learned_baseline"),
        default="es",
        help="MCCFR sampler. Use 'es' for stable full LimitHoldem training on this Windows setup.",
    )
    parser.add_argument("--data-dir", default=".\\data", help="Output directory for logs, profiles, and agents.")
    args = parser.parse_args()

    presets = {
        "smoke": {
            "iterations": 3,
            "export_every": 1,
            "checkpoint_every": 999999,
            "traversals": 2,
            "adv_batches": 2,
            "baseline_batches": 2,
            "batch_size": 64,
        },
        "starter": {
            "iterations": 31,
            "export_every": 10,
            "checkpoint_every": 20,
            "traversals": 20,
            "adv_batches": 10,
            "baseline_batches": 10,
            "batch_size": 128,
        },
        "medium": {
            "iterations": 61,
            "export_every": 20,
            "checkpoint_every": 30,
            "traversals": 30,
            "adv_batches": 15,
            "baseline_batches": 15,
            "batch_size": 128,
        },
    }
    defaults = presets[args.preset or "starter"]
    for key, value in defaults.items():
        if getattr(args, key) is None:
            setattr(args, key, value)

    return args


if __name__ == "__main__":
    args = parse_args()

    ctrl = Driver(
        t_prof=TrainingProfile(
            name=args.name,
            path_data=args.data_dir,
            sampler=args.sampler,
            game_cls=LimitHoldem,
            eval_modes_of_algo=(EvalAgentDeepCFR.EVAL_MODE_SINGLE,),
            n_traversals_per_iter=args.traversals,
            n_batches_adv_training=args.adv_batches,
            n_batches_per_iter_baseline=args.baseline_batches,
            n_batches_avrg_training=1,
            mini_batch_size_adv=args.batch_size,
            batch_size_baseline=args.batch_size,
            mini_batch_size_avrg=args.batch_size,
            max_buffer_size_adv=200000,
            max_buffer_size_baseline=200000,
            max_buffer_size_avrg=200000,
            log_export_freq=1,
            eval_agent_export_freq=args.export_every,
            checkpoint_freq=args.checkpoint_every,
            DISTRIBUTED=False,
        ),
        eval_methods={},
        n_iterations=args.iterations,
    )
    ctrl.run()

    last_export_iter = ((args.iterations - 1) // args.export_every) * args.export_every
    print(
        "\nLatest exported agent:",
        f"{args.data_dir}\\eval_agent\\{args.name}\\{last_export_iter}\\eval_agentSINGLE.pkl",
    )
