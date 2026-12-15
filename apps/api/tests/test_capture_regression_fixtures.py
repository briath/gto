import json
import re
from pathlib import Path

import pytest

from app.core.situation_parser import parse_situation_text
from app.models.schemas import PokerSituation


FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "capture_regression"
CARD_RE = re.compile(r"^[2-9TJQKA][cdhs]$")


def _fixture_paths():
    if not FIXTURE_DIR.exists():
        return []
    return sorted(FIXTURE_DIR.glob("*.json"))


@pytest.mark.parametrize("path", _fixture_paths())
def test_capture_regression_fixture(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    _validate_fixture_shape(path, data)

    case_type = data["case_type"]
    if case_type in {"parser_regression", "advisor_regression", "capture_quality_sample"}:
        parsed = parse_situation_text(data.get("input_text") or "", _defaults(data.get("expected_situation")))
        assert parsed["valid"] is bool(data.get("expected_valid", True))
        expected_situation = data.get("expected_situation")
        if expected_situation and parsed["situation"]:
            _assert_situation(expected_situation, parsed["situation"])
    elif case_type == "card_regression":
        assert data.get("expected_cards")
        for cards in data["expected_cards"].values():
            assert all(CARD_RE.match(card) for card in cards)


def test_capture_regression_fixtures_exist_or_skip():
    if not _fixture_paths():
        pytest.skip("No exported capture regression fixtures.")


def _validate_fixture_shape(path: Path, data: dict):
    required = {"case_id", "source_ref", "case_type", "input_text", "expected_valid", "tags", "created_at"}
    missing = required - set(data)
    assert not missing, f"Missing fixture fields: {sorted(missing)}"
    assert path.stem == data["case_id"]
    if data.get("expected_situation"):
        PokerSituation.model_validate(data["expected_situation"])
    for cards in (data.get("expected_cards") or {}).values():
        assert all(CARD_RE.match(card) for card in cards)


def _defaults(expected_situation):
    if not expected_situation:
        return {"street": "flop", "hero_position": "BTN", "villain_position": "BB", "small_blind": 0.5, "big_blind": 1}
    players = expected_situation.get("players") or []
    hero_seat = int(expected_situation.get("hero_seat") or 0)
    hero = next((player for player in players if player.get("seat") == hero_seat), players[0] if players else {})
    villain = next((player for player in players if player.get("seat") != hero_seat), {})
    return {
        "hero_position": hero.get("position"),
        "villain_position": villain.get("position"),
        "hero_stack": hero.get("stack"),
        "villain_stack": villain.get("stack"),
        "pot_size": expected_situation.get("pot_size"),
        "to_call": expected_situation.get("current_bet"),
        "street": expected_situation.get("street"),
        "small_blind": expected_situation.get("small_blind", 0.5),
        "big_blind": expected_situation.get("big_blind", 1),
        "ante": expected_situation.get("ante", 0),
    }


def _assert_situation(expected: dict, actual: PokerSituation):
    assert expected["hero_cards"] == actual.hero_cards
    assert expected["board_cards"] == actual.board_cards
    assert expected["street"] == actual.street.value
    assert float(expected["pot_size"]) == float(actual.pot_size)
    assert float(expected["current_bet"]) == float(actual.current_bet)
