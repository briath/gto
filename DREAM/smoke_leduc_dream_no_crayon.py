import os
import sys

sys.path.insert(0, ".")


class DummyCrayonWrapper:
    def __init__(
        self,
        name,
        runs_distributed,
        runs_cluster,
        chief_handle,
        path_log_storage=None,
        crayon_server_address="localhost",
    ):
        if path_log_storage is not None:
            os.makedirs(os.path.join(path_log_storage, str(name)), exist_ok=True)

    def update_from_log_buffer(self):
        pass

    def export_all(self, iter_nr):
        pass


import PokerRL._.CrayonWrapper as crayon_wrapper

crayon_wrapper.CrayonWrapper = DummyCrayonWrapper
sys.modules["PokerRL.rl.base_cls.workers.DriverBase"].CrayonWrapper = DummyCrayonWrapper

from DREAM_and_DeepCFR.EvalAgentDeepCFR import EvalAgentDeepCFR
from DREAM_and_DeepCFR.TrainingProfile import TrainingProfile
from DREAM_and_DeepCFR.workers.driver.Driver import Driver
from PokerRL.game.games import StandardLeduc


if __name__ == "__main__":
    ctrl = Driver(
        t_prof=TrainingProfile(
            name="SMOKE_LEDUC_DREAM",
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
            log_export_freq=999999,
            checkpoint_freq=999999,
            eval_agent_export_freq=999999,
        ),
        eval_methods={},
        n_iterations=1,
    )
    ctrl.run()
