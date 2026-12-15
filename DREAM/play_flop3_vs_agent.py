import os
import sys

sys.path.insert(0, ".")

from DREAM_and_DeepCFR.EvalAgentDeepCFR import EvalAgentDeepCFR
from PokerRL.game.InteractiveGame import InteractiveGame
from PokerRL.game.games import Flop3Holdem


DEFAULT_AGENT_PATH = os.path.join(
    "data",
    "eval_agent",
    "FLOP3_DREAM_MEDIUM",
    "100",
    "eval_agentSINGLE.pkl",
)


if __name__ == "__main__":
    agent_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AGENT_PATH
    eval_agent = EvalAgentDeepCFR.load_from_disk(path_to_eval_agent=agent_path)

    game = InteractiveGame(
        env_cls=Flop3Holdem,
        env_args=eval_agent.t_prof.module_args["env"],
        seats_human_plays_list=[0],
        eval_agent=eval_agent,
    )
    game.start_to_play()
