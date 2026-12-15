import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.mock_decision import MockDecisionEngine
from app.core.state import (
    calculate_amount_to_call,
    calculate_effective_stack,
    calculate_pot_odds,
    calculate_spr,
    get_legal_actions,
)
from app.main import app
from app.models.schemas import LegalActionType, PokerSituation, Street


client = TestClient(app)


def valid_situation(**overrides):
    data = {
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
            {
                "player_seat": 1,
                "street": "flop",
                "action_type": "check",
                "amount": 0,
            }
        ],
    }
    data.update(overrides)
    return data


def test_valid_flop_situation_passes():
    situation = PokerSituation.model_validate(valid_situation())

    assert situation.street == Street.FLOP
    assert situation.hero_cards == ["As", "Qs"]


def test_duplicate_cards_rejected():
    with pytest.raises(ValidationError, match="Duplicate cards"):
        PokerSituation.model_validate(valid_situation(board_cards=["As", "7s", "3d"]))


def test_invalid_board_street_rejected():
    with pytest.raises(ValidationError, match="preflop requires 0 board cards"):
        PokerSituation.model_validate(valid_situation(street="preflop"))


def test_missing_hero_rejected():
    with pytest.raises(ValidationError, match="hero_seat"):
        PokerSituation.model_validate(valid_situation(hero_seat=9))


def test_negative_stack_rejected():
    data = valid_situation()
    data["players"][0]["stack"] = -1

    with pytest.raises(ValidationError):
        PokerSituation.model_validate(data)


def test_action_history_rejects_check_facing_bet():
    data = valid_situation(
        current_bet=2.0,
        action_history=[
            {
                "player_seat": 1,
                "street": "flop",
                "action_type": "bet",
                "amount": 2.0,
            },
            {
                "player_seat": 0,
                "street": "flop",
                "action_type": "check",
                "amount": 0,
            },
        ],
    )

    with pytest.raises(ValidationError, match="check is only legal"):
        PokerSituation.model_validate(data)


def test_legal_actions_when_unopened():
    situation = PokerSituation.model_validate(valid_situation())

    actions = get_legal_actions(situation)
    action_types = [action.action_type for action in actions]

    assert action_types[0] == LegalActionType.CHECK
    assert LegalActionType.BET in action_types
    assert action_types[-1] == LegalActionType.ALL_IN


def test_legal_actions_facing_bet():
    situation = PokerSituation.model_validate(
        valid_situation(
            current_bet=3.0,
            action_history=[
                {
                    "player_seat": 1,
                    "street": "flop",
                    "action_type": "bet",
                    "amount": 3.0,
                }
            ],
        )
    )

    actions = get_legal_actions(situation)
    action_types = [action.action_type for action in actions]

    assert action_types[:2] == [LegalActionType.FOLD, LegalActionType.CALL]
    assert LegalActionType.RAISE in action_types
    assert LegalActionType.CHECK not in action_types


def test_effective_stack_spr_amount_to_call_and_pot_odds():
    situation = PokerSituation.model_validate(
        valid_situation(
            current_bet=3.0,
            action_history=[
                {
                    "player_seat": 1,
                    "street": "flop",
                    "action_type": "bet",
                    "amount": 3.0,
                }
            ],
        )
    )

    assert calculate_effective_stack(situation) == 28.0
    assert calculate_spr(situation) == pytest.approx(4.3077)
    assert calculate_amount_to_call(situation) == 3.0
    assert calculate_pot_odds(situation) == pytest.approx(0.3158)


def test_mock_decision_engine_is_deterministic():
    situation = PokerSituation.model_validate(valid_situation())
    engine = MockDecisionEngine()

    first = engine.analyze(situation)
    second = engine.analyze(situation)

    assert first.model_dump() == second.model_dump()
    assert first.source == "mock"
    assert first.recommended_action.ev_bb == max(
        item.ev_bb for item in first.action_evaluations
    )


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_decision_endpoint():
    response = client.post("/analyze-decision", json=valid_situation())

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "mock"
    assert body["recommended_action"]
    assert body["legal_actions"]

