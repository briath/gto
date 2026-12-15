from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_decision_api_launcher_checks_kb_and_starts_hidden_uvicorn():
    script = (ROOT / "scripts" / "start_decision_api.ps1").read_text(encoding="utf-8")

    assert "scripts\\check_kb_runtime_health.py" in script
    assert '"uvicorn"' in script
    assert '"app.main:app"' in script
    assert '"apps/api"' in script
    assert "-WindowStyle Hidden" in script
    assert "-RedirectStandardOutput $logFullPath" in script
    assert "/health" in script
    assert "Get-NetTCPConnection" in script
    assert "$attempt -le 10" in script
    assert "did not become healthy within 20 seconds" in script
