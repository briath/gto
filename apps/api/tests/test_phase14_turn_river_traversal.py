from app.models.schemas import PokerSituation, SolverSettings
from app.solvers.parsers.texas_solver_parser import find_decision_node, parse_node
from app.solvers.texas_solver import TexasSolverAdapter


def base_situation():
    return {
        "hero_cards": ["As", "Qs"],
        "board_cards": ["Qh", "7s", "3d"],
        "players": [
            {"seat": 0, "stack": 32.0, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 28.0, "is_active": True, "position": "BB"},
        ],
        "hero_seat": 0,
        "acting_seat": 0,
        "button_seat": 0,
        "small_blind": 0.5,
        "big_blind": 1.0,
        "ante": 0.0,
        "pot_size": 6.5,
        "current_bet": 0.0,
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def tree_with_turn_and_river():
    return parse_node(
        {
            "actions": ["BET 2.000000"],
            "player": 0,
            "childrens": {
                "BET 2.000000": {
                    "actions": ["CALL", "FOLD"],
                    "player": 1,
                    "childrens": {
                        "CALL": {
                            "node_type": "chance_node",
                            "dealcards": {
                                "Ah": {
                                    "actions": ["CHECK", "BET 4.000000"],
                                    "player": 1,
                                    "childrens": {
                                        "CHECK": {
                                            "node_type": "chance_node",
                                            "dealcards": {
                                                "2c": {
                                                    "actions": ["CHECK", "BET 6.000000"],
                                                    "player": 0,
                                                    "strategy": {
                                                        "actions": ["CHECK", "BET 6.000000"],
                                                        "strategy": {"AsQs": [0.4, 0.6]},
                                                    },
                                                }
                                            },
                                        }
                                    },
                                    "strategy": {
                                        "actions": ["CHECK", "BET 4.000000"],
                                        "strategy": {"AsQs": [0.7, 0.3]},
                                    },
                                }
                            },
                        }
                    },
                    "strategy": {"actions": ["CALL", "FOLD"], "strategy": {"AsQs": [1.0, 0.0]}},
                }
            },
            "strategy": {"actions": ["BET 2.000000"], "strategy": {"AsQs": [1.0]}},
        }
    )


def test_turn_traversal_resolves_dealcard_node():
    situation = PokerSituation.model_validate(
        {
            **base_situation(),
            "board_cards": ["Qh", "7s", "3d", "Ah"],
            "street": "turn",
            "acting_seat": 1,
            "action_history": [
                {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0},
                {"player_seat": 0, "street": "flop", "action_type": "bet", "amount": 2.0},
                {"player_seat": 1, "street": "flop", "action_type": "call", "amount": 2.0},
            ],
        }
    )

    node, path, resolution = find_decision_node(tree_with_turn_and_river(), situation)

    assert resolution == "resolved"
    assert path == "root/BET 2.000000/CALL/Chance:Ah"
    assert node.actions == ["CHECK", "BET 4.000000"]


def test_missing_turn_card_marks_resolution_unsupported():
    situation = PokerSituation.model_validate(
        {
            **base_situation(),
            "board_cards": ["Qh", "7s", "3d", "Kd"],
            "street": "turn",
            "acting_seat": 1,
            "action_history": [
                {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0},
                {"player_seat": 0, "street": "flop", "action_type": "bet", "amount": 2.0},
                {"player_seat": 1, "street": "flop", "action_type": "call", "amount": 2.0},
            ],
        }
    )

    node, path, resolution = find_decision_node(tree_with_turn_and_river(), situation)

    assert node.node_type == "chance_node"
    assert path == "root/BET 2.000000/CALL"
    assert resolution == "chance_card_not_found:Kd"


def test_river_traversal_resolves_second_dealcard_node():
    situation = PokerSituation.model_validate(
        {
            **base_situation(),
            "board_cards": ["Qh", "7s", "3d", "Ah", "2c"],
            "street": "river",
            "acting_seat": 0,
            "action_history": [
                {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0},
                {"player_seat": 0, "street": "flop", "action_type": "bet", "amount": 2.0},
                {"player_seat": 1, "street": "flop", "action_type": "call", "amount": 2.0},
                {"player_seat": 1, "street": "turn", "action_type": "check", "amount": 0},
            ],
        }
    )

    node, path, resolution = find_decision_node(tree_with_turn_and_river(), situation)

    assert resolution == "resolved"
    assert path == "root/BET 2.000000/CALL/Chance:Ah/CHECK/Chance:2c"
    assert node.actions == ["CHECK", "BET 6.000000"]


def test_translator_uses_flop_root_board_and_turn_dump_depth():
    situation = PokerSituation.model_validate({**base_situation(), "board_cards": ["Qh", "7s", "3d", "Ah"], "street": "turn"})
    adapter = TexasSolverAdapter()

    solver_input = adapter.build_input(situation, SolverSettings(dump_rounds=1))
    commands = adapter.build_commands(solver_input)

    assert solver_input.board_cards == ["Qh", "7s", "3d"]
    assert solver_input.dump_rounds == 2
    assert "set_board Qh,7s,3d" in commands
    assert "set_dump_rounds 2" in commands


def test_capability_supports_turn_and_rejects_preflop():
    adapter = TexasSolverAdapter()
    turn = PokerSituation.model_validate({**base_situation(), "board_cards": ["Qh", "7s", "3d", "Ah"], "street": "turn"})
    preflop = PokerSituation.model_validate({**base_situation(), "board_cards": [], "street": "preflop"})

    assert adapter.explain_capability(turn).can_solve is True
    assert adapter.explain_capability(preflop).can_solve is False
