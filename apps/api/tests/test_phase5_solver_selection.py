import json
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import PokerSituation
from app.solvers.parsers.texas_solver_parser import (
    find_decision_node,
    find_hero_combo,
    parse_node,
)
from app.solvers.config import get_solver_config
from app.solvers.registry import get_solver_adapter
from app.solvers.texas_solver import TexasSolverAdapter


client = TestClient(app)


def situation_data():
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
        "action_history": [
            {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}
        ],
    }


def test_solver_status_fake_default(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_ENABLED", raising=False)
    monkeypatch.delenv("REAL_SOLVER_KIND", raising=False)
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)

    response = client.get("/solver/status")

    assert response.status_code == 200
    body = response.json()
    assert body["real_solver_enabled"] is False
    assert body["selected_adapter"] == "fake_external_solver"
    assert body["fallback"] == "fake_external_solver"


def test_solver_status_real_command_missing(monkeypatch):
    monkeypatch.setenv("REAL_SOLVER_ENABLED", "true")
    monkeypatch.setenv("REAL_SOLVER_KIND", "texas_solver")
    monkeypatch.setenv("REAL_SOLVER_COMMAND", "C:/missing/TexasSolverConsole.exe")

    response = client.get("/solver/status")

    assert response.status_code == 200
    body = response.json()
    assert body["real_solver_enabled"] is True
    assert body["solver_kind"] == "texas_solver"
    assert body["command_configured"] is True
    assert body["binary_found"] is False
    assert body["selected_adapter"] == "fake_external_solver"


def test_registry_returns_fake_by_default(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_ENABLED", raising=False)
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)

    assert get_solver_adapter().name == "fake_external_solver"


def test_real_adapter_skeleton_capability():
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())

    capability = adapter.explain_capability(situation)

    assert capability.can_solve is True
    assert capability.solver_name == "texas_solver"


def test_real_adapter_missing_command_error(monkeypatch):
    monkeypatch.delenv("REAL_SOLVER_COMMAND", raising=False)
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())

    try:
        adapter.run(adapter.build_input(situation))
    except Exception as exc:
        assert "not configured" in str(exc)
    else:
        raise AssertionError("Expected missing command error")


def test_translator_fixture():
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())
    commands = adapter.build_commands(adapter.build_input(situation))

    assert "set_pot 6.5" in commands
    assert "set_board Qh,7s,3d" in commands
    assert "set_range_ip AA,KK,QQ" in commands
    assert "22+" not in commands
    assert "build_tree" in commands
    assert "dump_result result.json" in commands


def test_parser_fixture():
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())
    payload = json.loads(Path("apps/api/tests/fixtures/solver/texas_solver_output_sample.json").read_text(encoding="utf-8"))

    analysis = adapter.parse_output(payload, situation)

    assert analysis.source == "solver"
    assert analysis.metadata["solver_name"] == "texas_solver"
    assert analysis.recommended_action.label == "Bet 33% pot"


def test_parser_real_root_strategy_shape():
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())
    payload = json.loads(
        Path("apps/api/tests/fixtures/solver/texas_solver_real_root_strategy_sample.json").read_text(encoding="utf-8")
    )

    analysis = adapter.parse_output(payload, situation)

    assert analysis.recommended_action.action_type == "check"
    assert analysis.recommended_action.frequency_percent == 77.28
    assert analysis.recommended_action.verdict == "best"
    assert analysis.metadata["has_real_ev"] is False
    assert analysis.metadata["has_real_frequencies"] is True
    assert analysis.metadata["ev_source"] == "not_available"
    assert analysis.metadata["frequency_source"] == "texas_solver_strategy"
    assert analysis.metadata["node_path"] == "root"
    assert "EV" in analysis.explanation


def test_parser_uses_action_evs_when_present():
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())
    payload = {
        "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
        "node_type": "action_node",
        "player": 0,
        "strategy": {
            "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
            "strategy": {"AsQs": [0.8, 0.15, 0.05]},
            "action_evs_bb": {"AsQs": [0.12, 0.41, -0.08]},
        },
    }

    analysis = adapter.parse_output(payload, situation)

    assert analysis.metadata["has_real_ev"] is True
    assert analysis.metadata["ev_source"] == "texas_solver_action_evs"
    assert analysis.metadata["ev_unit"] == "bb"
    assert analysis.recommended_action.label == "Bet 31% pot"
    assert analysis.recommended_action.ev_bb == 0.41
    assert analysis.recommended_action.verdict == "best"
    assert analysis.action_evaluations[0].label == "Bet 31% pot"


def test_parser_normalizes_solver_unit_action_evs_to_bb():
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate({**situation_data(), "big_blind": 2.0, "small_blind": 1.0})
    payload = {
        "actions": ["CHECK", "BET 2.000000"],
        "node_type": "action_node",
        "player": 0,
        "strategy": {"actions": ["CHECK", "BET 2.000000"], "strategy": {"QsAs": [0.9, 0.1]}},
        "action_evs": {"AsQs": [-0.2, 0.6]},
    }

    analysis = adapter.parse_output(payload, situation)

    assert analysis.metadata["has_real_ev"] is True
    assert analysis.metadata["ev_unit"] == "solver_units_normalized_to_bb"
    assert analysis.recommended_action.ev_bb == 0.3


def test_find_hero_combo_reverse_order():
    combo = find_hero_combo({"QsAs": [0.2, 0.8]}, ["As", "Qs"])

    assert combo == "QsAs"


def test_action_history_traverses_to_matching_child_node():
    situation = PokerSituation.model_validate(
        {
            **situation_data(),
            "acting_seat": 1,
            "action_history": [
                {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0},
                {"player_seat": 0, "street": "flop", "action_type": "bet", "amount": 2.1},
            ],
        }
    )
    root = parse_node(
        {
            "actions": ["CHECK", "BET 2.000000", "BET 5.000000"],
            "player": 0,
            "childrens": {
                "BET 2.000000": {
                    "actions": ["CALL", "FOLD"],
                    "player": 1,
                    "strategy": {"actions": ["CALL", "FOLD"], "strategy": {"AsQs": [0.4, 0.6]}},
                }
            },
            "strategy": {"actions": ["CHECK", "BET 2.000000", "BET 5.000000"], "strategy": {"AsQs": [0.2, 0.7, 0.1]}},
        }
    )

    node, path, resolution = find_decision_node(root, situation)

    assert path == "root/BET 2.000000"
    assert resolution == "resolved"
    assert node.player == 1
    assert node.actions == ["CALL", "FOLD"]


def test_action_history_chance_node_without_board_card_is_marked_unsupported():
    situation = PokerSituation.model_validate(
        {
            **situation_data(),
            "acting_seat": 1,
            "current_bet": 2.0,
            "action_history": [
                {"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0},
                {"player_seat": 0, "street": "flop", "action_type": "bet", "amount": 2.0},
                {"player_seat": 1, "street": "flop", "action_type": "call", "amount": 2.0},
            ],
        }
    )
    root = parse_node(
        {
            "actions": ["BET 2.000000"],
            "player": 0,
            "childrens": {
                "BET 2.000000": {
                    "actions": ["CALL", "FOLD"],
                    "player": 1,
                    "childrens": {"CALL": {"node_type": "chance_node", "deal_number": 0}},
                    "strategy": {"actions": ["CALL", "FOLD"], "strategy": {"AsQs": [1.0, 0.0]}},
                }
            },
            "strategy": {"actions": ["BET 2.000000"], "strategy": {"AsQs": [1.0]}},
        }
    )

    node, path, resolution = find_decision_node(root, situation)

    assert path == "root/BET 2.000000/CALL"
    assert node.node_type == "chance_node"
    assert resolution == "chance_card_not_available"


def test_texas_solver_adapter_runs_configured_command(monkeypatch, tmp_path):
    fake_binary = Path("apps/api/tests/fixtures/solver/fake_texas_solver_binary.py").resolve()
    command = f"{sys.executable} {fake_binary}"
    monkeypatch.setenv("REAL_SOLVER_COMMAND", command)
    monkeypatch.setenv("REAL_SOLVER_INPUT_MODE", "cli_args")
    monkeypatch.setenv("SOLVER_RUNS_DIR", str(tmp_path))

    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())

    analysis = adapter.solve(situation)

    assert analysis.source == "solver"
    assert analysis.metadata["real_solver"] is True
    assert Path(str(analysis.metadata["input_file"])).exists()
    assert Path(str(analysis.metadata["output_file"])).exists()
    assert analysis.recommended_action.label == "Bet 33% pot"


@pytest.mark.skipif(os.getenv("RUN_REAL_SOLVER_TESTS") != "true", reason="real TexasSolver binary test is opt-in")
def test_real_texas_solver_smoke_opt_in(monkeypatch, tmp_path):
    monkeypatch.setenv("SOLVER_RUNS_DIR", str(tmp_path))
    adapter = TexasSolverAdapter()
    situation = PokerSituation.model_validate(situation_data())

    analysis = adapter.solve(situation)

    assert analysis.source == "solver"
    assert analysis.metadata["solver_kind"] == "texas_solver"
    assert analysis.metadata["has_real_ev"] is True
    assert analysis.metadata["ev_source"] == "texas_solver_action_evs"


def test_decision_analysis_metadata():
    response = client.post("/analyze-decision", json=situation_data())

    assert response.status_code == 200
    assert response.json()["metadata"]["solver_kind"] == "mock"
