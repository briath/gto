from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_fill_continuation_monitor_waits_then_restarts_manifest_launcher():
    monitor = (ROOT / "scripts" / "wait_and_restart_kb_mass_fill.ps1").read_text(encoding="utf-8")
    launcher = (ROOT / "scripts" / "start_kb_fill_continuation.ps1").read_text(encoding="utf-8")

    assert "while ($fillPid -and (Get-Process -Id $fillPid" in monitor
    assert "scripts\\start_kb_mass_fill.ps1" in monitor
    assert "-WindowStyle Hidden" in launcher
    assert "reports\\kb_fill_continuation.pid" in launcher
    assert "KB fill continuation already runs" in launcher
