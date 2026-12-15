import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.normalization import build_cache_key
from app.main import app
from app.models.schemas import PokerSituation, SolverSettings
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
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def test_solver_settings_validate_range_tokens():
    settings = SolverSettings(ip_range="AKs,AA,AQo,KQ:0.50,AQs:1.0", oop_range="QQ,JTs:0.25,98s")

    assert settings.ip_range == "AA,AKs,AQs,AQo,KQ:0.5"


def test_solver_settings_reject_texas_solver_shorthand():
    with pytest.raises(ValidationError):
        SolverSettings(ip_range="22+,A2s+", oop_range="QQ")


def test_translator_uses_custom_settings():
    situation = PokerSituation.model_validate(situation_data())
    settings = SolverSettings(
        ip_range="AA,AKs",
        oop_range="QQ,JTs",
        bet_sizes=[0.25, 1.25],
        raise_sizes=[2.0],
        accuracy=0.02,
        max_iteration=77,
        threads=2,
    )
    adapter = TexasSolverAdapter()

    commands = adapter.build_commands(adapter.build_input(situation, settings))

    assert "set_range_ip AA,AKs" in commands
    assert "set_range_oop QQ,JTs" in commands
    assert "set_bet_sizes ip,flop,bet,25,125" in commands
    assert "set_bet_sizes ip,flop,raise,200" in commands
    assert "set_accuracy 0.02" in commands
    assert "set_max_iteration 77" in commands
    assert "set_thread_num 2" in commands


def test_cache_key_changes_when_solver_settings_change():
    situation = PokerSituation.model_validate(situation_data())
    first = SolverSettings(ip_range="AA,AKs", oop_range="QQ,JTs")
    second = SolverSettings(ip_range="AA,AQs", oop_range="QQ,JTs")

    assert build_cache_key(situation, first) != build_cache_key(situation, second)


def test_cache_key_is_stable_for_range_order_and_weight_format():
    situation = PokerSituation.model_validate(situation_data())
    first = SolverSettings(ip_range="AKs,AA,AQs:1.0,KQ:0.50", oop_range="JTs,QQ")
    second = SolverSettings(ip_range="AA,AQs,AKs,KQ:0.5", oop_range="QQ,JTs")

    assert first.ip_range == "AA,AKs,AQs,KQ:0.5"
    assert second.ip_range == "AA,AKs,AQs,KQ:0.5"
    assert build_cache_key(situation, first) == build_cache_key(situation, second)


def test_validate_settings_endpoint():
    response = client.post(
        "/solver/validate-settings",
        json={"ip_range": "AA,AKs", "oop_range": "QQ,JTs", "bet_sizes": [0.33], "raise_sizes": [2.5]},
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_solve_job_stores_settings():
    payload = {
        "situation": situation_data(),
        "solver_name": "texas_solver",
        "settings": {"ip_range": "AA,AKs", "oop_range": "QQ,JTs", "bet_sizes": [0.33], "raise_sizes": [2.5]},
    }

    response = client.post("/solve-jobs", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["settings"]["ip_range"] == "AA,AKs"
