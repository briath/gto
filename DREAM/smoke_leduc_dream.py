import sys

sys.path.insert(0, ".")

from DREAM_and_DeepCFR.EvalAgentDeepCFR import EvalAgentDeepCFR
from DREAM_and_DeepCFR.TrainingProfile import TrainingProfile
from DREAM_and_DeepCFR.workers.driver.Driver import Driver
from PokerRL.game.games import StandardLeduc


if __name__ == "__main__":
    ctrl = Driver(
        t_prof=TrainingProfile(
            name="SMOKE_LEDUC_DREAM_CRAYON",
            path_data=".\\data",
            n_traversals_per_iter=2,
            n_batches_adv_training=1,
            n_batches_avrg_training=1,
            n_batches_per_iter_baseline=1,
            mini_batch_size_adv=2,
            mini_batch_size_avrg=2,
            batch_size_baseline=2,
            max_buffer_size_adv=100,
            max_buffer_size_avrg=100,
            max_buffer_size_baseline=100,
            sampler="learned_baseline",
            game_cls=StandardLeduc,
            eval_modes_of_algo=(EvalAgentDeepCFR.EVAL_MODE_SINGLE,),
            DISTRIBUTED=False,
            log_export_freq=1,
            checkpoint_freq=999999,
            eval_agent_export_freq=999999,
        ),
        eval_methods={},
        n_iterations=1,
    )
    ctrl.run()
