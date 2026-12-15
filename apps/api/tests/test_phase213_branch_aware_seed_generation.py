from pathlib import Path

import pytest

from app.core.kb_seed_pack import build_seed_situation, generate_seed_situations, load_seed_config
from app.core.spot_library import build_spot_id
from app.core.state import calculate_amount_to_call
from app.models.schemas import ActionType
from app.solvers.external_solver import ExternalSolverAdapter
from app.solvers.parsers.texas_solver_parser import find_decision_node, match_action, parse_node, real_node_evaluations


ROOT = Path(__file__).resolve().parents[3]
CHECK_CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def _config(action: str = "bet"):
    return {
        "pot_bb": 6.0,
        "preflop_open_bb": 2.5,
        "bb_call_bb": 2.5,
        "hero_stack_offset_bb": 4.5,
        "flop_oop_action": action,
        "flop_oop_bet_fraction": 0.33,
    }


def test_donk_bet_seed_preserves_solver_tree_root_and_current_table_state():
    situation = build_seed_situation(_config(), 20.0, ["Ah", "7d", "2c"], ["As", "Kd"])
    solver_input = ExternalSolverAdapter().build_input(situation)

    assert situation.action_history[-1].action_type == ActionType.BET
    assert situation.action_history[-1].amount == 1.98
    assert situation.pot_size == 7.98
    assert situation.current_bet == 1.98
    assert calculate_amount_to_call(situation) == 1.98
    assert situation.players[0].stack == 18.02
    assert solver_input.pot_size == 6.0
    assert solver_input.effective_stack == 20.0


def test_donk_bet_seed_has_distinct_spot_id_from_check_node():
    check = generate_seed_situations(load_seed_config(str(CHECK_CONFIG)), limit=1)[0].situation
    donk = build_seed_situation(_config(), 20.0, check.board_cards, check.hero_cards)

    assert build_spot_id(check) != build_spot_id(donk)


def test_seed_generator_rejects_unknown_oop_action():
    with pytest.raises(ValueError, match="check or bet"):
        build_seed_situation(_config("raise"), 20.0, ["Ah", "7d", "2c"], ["As", "Kd"])


def test_donk_bet_history_traverses_texas_solver_tree_to_btn_decision():
    situation = build_seed_situation(_config(), 20.0, ["Ah", "7d", "2c"], ["As", "Kd"])
    root = parse_node(
        {
            "actions": ["CHECK", "BET 1.980000", "BET 4.500000"],
            "player": 1,
            "childrens": {
                "BET 1.980000": {
                    "actions": ["CALL", "FOLD", "RAISE 5.940000"],
                    "player": 0,
                    "strategy": {"actions": ["CALL", "FOLD", "RAISE 5.940000"], "strategy": {"AsKd": [0.5, 0.4, 0.1]}},
                }
            },
            "strategy": {"actions": ["CHECK", "BET 1.980000", "BET 4.500000"], "strategy": {"AsKd": [0.5, 0.3, 0.2]}},
        }
    )

    node, path, resolution = find_decision_node(root, situation)

    assert path == "root/BET 1.980000"
    assert resolution == "resolved"
    assert node.player == 0
    assert node.actions == ["CALL", "FOLD", "RAISE 5.940000"]

    evaluations = real_node_evaluations(node, [0.5, 0.4, 0.1], situation, [0.1, -0.2, 0.3])
    assert evaluations[0].label == "Call 1.98"
    assert evaluations[0].amount == 1.98


def test_cbet_branch_builds_bb_decision_and_traverses_by_position():
    config = _config("check")
    config.update({"hero_position": "BB", "flop_ip_action": "bet", "flop_ip_bet_fraction": 0.33})
    situation = build_seed_situation(config, 20.0, ["Ah", "7d", "2c"], ["As", "Kd"])
    solver_input = ExternalSolverAdapter().build_input(situation)
    root = parse_node(
        {
            "actions": ["CHECK", "BET 1.980000"],
            "player": 1,
            "childrens": {
                "CHECK": {
                    "actions": ["CHECK", "BET 1.980000"],
                    "player": 0,
                    "childrens": {
                        "BET 1.980000": {
                            "actions": ["CALL", "FOLD", "RAISE 5.940000"],
                            "player": 1,
                            "strategy": {"actions": ["CALL", "FOLD", "RAISE 5.940000"], "strategy": {"AsKd": [0.5, 0.4, 0.1]}},
                        }
                    },
                }
            },
        }
    )

    node, path, resolution = find_decision_node(root, situation)

    assert situation.hero_seat == 2
    assert situation.acting_seat == 2
    assert situation.current_bet == 1.98
    assert situation.pot_size == 7.98
    assert situation.players[1].stack == 22.52
    assert calculate_amount_to_call(situation) == 1.98
    assert solver_input.pot_size == 6.0
    assert solver_input.effective_stack == 20.0
    assert path == "root/CHECK/BET 1.980000"
    assert resolution == "resolved"
    assert node.player == 1


def test_money_action_matching_rejects_distant_solver_branch():
    assert match_action(["BET 2.000000", "BET 10.000000"], ActionType.BET, 4.125) is None
    assert match_action(["BET 2.000000", "BET 10.000000"], ActionType.BET, 1.815) == "BET 2.000000"


def test_cbet_traversal_reports_missing_requested_branch():
    config = _config("check")
    config.update({"hero_position": "BB", "flop_ip_action": "bet", "flop_ip_bet_fraction": 0.75})
    situation = build_seed_situation(config, 10.0, ["Ah", "7d", "2c"], ["As", "Kd"])
    root = parse_node(
        {
            "actions": ["CHECK", "BET 2.000000", "BET 10.000000"],
            "player": 1,
            "childrens": {
                "CHECK": {
                    "actions": ["CHECK", "BET 2.000000", "BET 10.000000"],
                    "player": 0,
                    "childrens": {},
                }
            },
        }
    )

    _, path, resolution = find_decision_node(root, situation)

    assert path == "root/CHECK"
    assert resolution == "action_not_found:bet:4.5"
