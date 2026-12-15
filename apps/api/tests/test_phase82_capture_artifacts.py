import importlib.util
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _script_module():
    path = Path(__file__).resolve().parents[3] / "scripts" / "capture_to_inbox.py"
    spec = importlib.util.spec_from_file_location("capture_to_inbox", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _payload(source_ref: str):
    return {
        "source": "phase82_capture",
        "source_ref": source_ref,
        "mode": "text",
        "text": "Hero BTN AhKh 42bb, BB 38bb. Flop As 7d 2c. Pot 6.5bb. BB check.",
        "actor": "phase82_actor",
        "auto_parse": True,
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1},
        "external_artifacts": [{"kind": "screenshot", "path": "captures/phase82.png"}],
    }


def test_inbox_accepts_and_returns_external_artifacts():
    response = client.post("/decision/inbox", json=_payload("artifact_valid"))

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "parsed"
    assert body["external_artifacts"][0]["kind"] == "screenshot"
    assert body["external_artifacts"][0]["path"] == "captures/phase82.png"

    history = client.get("/decision/inbox", params={"source": "phase82_capture"})
    assert history.status_code == 200
    item = next(item for item in history.json()["items"] if item["source_ref"] == "artifact_valid")
    assert item["external_artifacts"][0]["path"] == "captures/phase82.png"


def test_duplicate_inbox_keeps_existing_artifacts():
    first = client.post("/decision/inbox", json=_payload("artifact_duplicate"))
    second_payload = _payload("artifact_duplicate")
    second_payload["external_artifacts"] = [{"kind": "screenshot", "path": "captures/new.png"}]
    second = client.post("/decision/inbox", json=second_payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["status"] == "duplicate"
    assert second.json()["external_artifacts"][0]["path"] == "captures/phase82.png"


def test_capture_script_builds_payload_with_artifact_path(tmp_path):
    module = _script_module()
    screenshot = tmp_path / "shot.png"
    screenshot.write_bytes(b"fake")
    config = {
        "source": "screen_capture_local",
        "actor": "local_operator",
        "defaults": {"hero_position": "BTN", "villain_position": "BB", "big_blind": 1},
    }

    payload = module.build_inbox_payload(config, "table_1_20260520_120301", "Hero BTN AhKh", screenshot, True)

    assert payload["source"] == "screen_capture_local"
    assert payload["source_ref"] == "table_1_20260520_120301"
    assert payload["external_artifacts"] == [{"kind": "screenshot", "path": str(screenshot)}]
    assert payload["auto_parse"] is True


def test_capture_script_source_ref_is_stable():
    module = _script_module()

    source_ref = module.generate_source_ref({"table_id": "table_9"}, datetime(2026, 5, 20, 12, 3, 1))

    assert source_ref == "table_9_20260520_120301"
