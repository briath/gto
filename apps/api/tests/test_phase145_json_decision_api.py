import json
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.decision_json_adapter import parse_decision_json
from app.core.state import get_derived_metrics
from app.main import app


client = TestClient(app)
ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "examples" / "decision_json"


def _load(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def test_json_adapter_converts_valid_spot_and_preserves_tournament_context():
    parsed = parse_decision_json(_load("btn_vs_bb_flop_ready.json"))

    assert parsed.valid is True
    assert parsed.situation is not None
    assert parsed.situation.hero_cards == ["Ah", "Kh"]
    assert parsed.situation.hero_seat == 3
    assert parsed.situation.button_seat == 3
    assert parsed.situation.tournament_context["stage"] == "middle"
    assert parsed.situation.tournament_context["table_stack_pressure"]["hero_covers_seats"] == [2]
    assert parsed.situation.action_history[0].action_type.value == "bet"


def test_json_adapter_uses_opponent_bet_for_amount_to_call():
    parsed = parse_decision_json(_load("btn_vs_bb_flop_missing.json"))

    assert parsed.valid is True
    metrics = get_derived_metrics(parsed.situation)
    assert metrics.amount_to_call == 4.2
    assert metrics.pot_odds == 0.3182


def test_json_adapter_reports_missing_required_fields():
    parsed = parse_decision_json(_load("invalid_missing_stack.json"))

    assert parsed.valid is False
    assert "hero.stack" in parsed.missing_fields
    assert "players" in parsed.missing_fields


def test_decision_from_json_endpoint_returns_categorized_response():
    payload = _load("btn_vs_bb_flop_ready.json")
    response = client.post("/decision/from-json", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ready", "similar", "queued", "fallback", "no_solution", "unsupported"}
    assert "best_action" in body
    assert isinstance(body["plus_ev_actions"], list)
    assert isinstance(body["minus_ev_actions"], list)
    assert body["situation"]["tournament_context"]["table_stack_pressure"]["effective_stack_bb"] == 38.0
    assert "stack_pressure" in body["derived_input"]


def test_decision_from_json_endpoint_returns_invalid_for_bad_json():
    response = client.post("/decision/from-json", json=_load("invalid_missing_stack.json"))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "invalid"
    assert "hero.stack" in body["missing_fields"]


def test_decision_from_json_can_queue_missing_solution_without_fallback():
    payload = _load("btn_vs_bb_flop_missing.json")
    payload["allow_mock_fallback"] = False
    payload["allow_similar"] = False
    payload["auto_queue"] = True

    response = client.post("/decision/from-json", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"queued", "unsupported"}
    if body["status"] == "queued":
        assert body["job_id"] is not None


def test_answer_from_json_cli_outputs_decision_json():
    completed = subprocess.run(
        [sys.executable, "scripts/answer_from_json.py", str(EXAMPLES / "btn_vs_bb_flop_ready.json")],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert "status" in body
    assert "summary_ru" in body
