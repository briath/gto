from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _text_payload(source_ref: str, text: str = None, **overrides):
    payload = {
        "source": "phase81_ocr",
        "source_ref": source_ref,
        "mode": "text",
        "text": text or "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check.",
        "actor": "phase81_actor",
        "auto_parse": True,
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1},
    }
    payload.update(overrides)
    return payload


def _situation():
    return {
        "hero_cards": ["Ah", "Kh"],
        "board_cards": ["As", "7d", "2c"],
        "players": [
            {"seat": 0, "stack": 42, "is_active": True, "position": "BTN"},
            {"seat": 1, "stack": 38, "is_active": True, "position": "BB"},
        ],
        "hero_seat": 0,
        "acting_seat": 0,
        "button_seat": 0,
        "small_blind": 0.5,
        "big_blind": 1,
        "ante": 0,
        "pot_size": 6.5,
        "current_bet": 0,
        "street": "flop",
        "action_history": [{"player_seat": 1, "street": "flop", "action_type": "check", "amount": 0}],
    }


def test_text_inbox_parses_valid_situation():
    response = client.post("/decision/inbox", json=_text_payload("text_valid"))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "parsed"
    assert body["valid"] is True
    assert body["situation"]["hero_cards"] == ["Ah", "Kh"]
    assert body["normalized_spot"]
    assert body["spot_id"]


def test_structured_inbox_accepts_valid_situation():
    response = client.post(
        "/decision/inbox",
        json={
            "source": "phase81_structured",
            "source_ref": "structured_valid",
            "mode": "structured",
            "situation": _situation(),
            "actor": "phase81_actor",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "parsed"
    assert body["valid"] is True
    assert body["situation"]["board_cards"] == ["As", "7d", "2c"]


def test_invalid_text_inbox_returns_invalid():
    response = client.post("/decision/inbox", json=_text_payload("invalid_text", text="Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c."))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "invalid"
    assert body["valid"] is False
    assert "pot_size" in body["parse_result"]["missing_fields"]


def test_auto_parse_false_returns_received():
    response = client.post("/decision/inbox", json=_text_payload("received_only", auto_parse=False))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "received"
    assert body["valid"] is False
    assert body["parse_result"] is None


def test_inbox_deduplicates_by_source_ref():
    first = client.post("/decision/inbox", json=_text_payload("dedupe_ref"))
    second = client.post("/decision/inbox", json=_text_payload("dedupe_ref"))

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["status"] == "duplicate"
    assert second.json()["inbox_id"] == first.json()["inbox_id"]


def test_inbox_history_filters_source_and_status():
    client.post("/decision/inbox", json=_text_payload("history_parsed"))

    response = client.get("/decision/inbox", params={"source": "phase81_ocr", "status": "parsed"})

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= 1
    assert all(item["source"] == "phase81_ocr" for item in body["items"])
    assert all(item["status"] == "parsed" for item in body["items"])
