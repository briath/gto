from __future__ import annotations

from typing import List

from app.solvers.models import SolverInput


def cards_for_texas_solver(cards: List[str]) -> str:
    return ",".join(cards)


def translate_to_texas_solver_commands(solver_input: SolverInput) -> str:
    bet_sizes = ",".join(str(int(size * 100)) for size in solver_input.bet_tree.bet_sizes)
    raise_sizes = ",".join(str(int(size * 100)) for size in solver_input.bet_tree.raise_sizes)
    lines = [
        f"set_pot {solver_input.pot_size}",
        f"set_effective_stack {solver_input.effective_stack}",
        f"set_board {cards_for_texas_solver(solver_input.board_cards)}",
        f"set_range_ip {solver_input.ranges['ip_range']}",
        f"set_range_oop {solver_input.ranges['oop_range']}",
        f"set_bet_sizes ip,flop,bet,{bet_sizes}",
        f"set_bet_sizes oop,flop,bet,{bet_sizes}",
        f"set_bet_sizes ip,flop,raise,{raise_sizes}",
        f"set_bet_sizes oop,flop,raise,{raise_sizes}",
        f"set_accuracy {solver_input.accuracy}",
        f"set_max_iteration {solver_input.max_iteration}",
        f"set_thread_num {solver_input.threads}",
        "build_tree",
        "start_solve",
        f"set_dump_rounds {solver_input.dump_rounds}",
        "dump_result result.json",
    ]
    return "\n".join(lines) + "\n"
