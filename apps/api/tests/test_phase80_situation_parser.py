from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.db.repositories import list_knowledge_base_events


client = TestClient(app)


def _parse(text: str, **extra):
    payload = {
        "text": text,
        "actor": "phase80_actor",
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1},
    }
    payload.update(extra)
    return client.post("/decision/parse-situation", json=payload)


def test_parse_compact_hero_cards_and_flop_board():
    response = _parse("Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check, hero to act.")

    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    assert body["situation"]["hero_cards"] == ["Ah", "Kh"]
    assert body["situation"]["board_cards"] == ["As", "7d", "2c"]
    assert body["situation"]["pot_size"] == 6.5
    assert body["confidence_level"] == "high"


def test_parse_spaced_cards_and_to_call_amount():
    response = _parse("BTN Ah Kh stack 31bb. BB 29bb. Flop Qs 8d 3c. Pot 7bb. to call 2.5bb.")

    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    assert body["situation"]["current_bet"] == 2.5
    assert body["situation"]["action_history"][0]["action_type"] == "bet"


def test_parse_missing_pot_returns_warning_and_missing_field():
    response = _parse("Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. BB check.")

    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert "pot_size" in body["missing_fields"]
    assert body["confidence_level"] in {"medium", "low"}


def test_parse_duplicate_cards_is_invalid():
    response = _parse("Hero BTN AhKh 42bb, BB 38bb. Flop Ah 7d 2c. Pot 6.5bb. BB check.")

    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert body["errors"]


def test_parse_saves_draft_event():
    response = _parse("Hero BTN QhJh 42bb, BB 38bb. Flop Qs 8d 2c. Pot 6.5bb. BB check.")

    assert response.status_code == 200
    body = response.json()
    assert body["draft_event_id"] is not None
    with SessionLocal() as db:
        events = list_knowledge_base_events(db, 10)
    assert any(event.event_type == "decision_situation_draft_created" for event in events)
