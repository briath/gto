import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)
ROOT = Path(__file__).resolve().parents[3]


def test_compact_decision_from_json_endpoint_returns_small_answer():
    payload = json.loads((ROOT / "examples" / "decision_json" / "btn_vs_bb_flop_ready.json").read_text(encoding="utf-8"))

    response = client.post("/decision/from-json/compact", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert "status" in body
    assert "summary_ru" in body
    assert "best_action" in body
    assert "advisor_response" not in body
    assert "normalized_spot" not in body
