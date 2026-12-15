from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_operator_status_script_reports_process_api_kb_and_fill_log():
    script = (ROOT / "scripts" / "status_pokerbot.ps1").read_text(encoding="utf-8")

    assert "reports\\decision_api.pid" in script
    assert "reports\\kb_mass_fill.pid" in script
    assert "reports\\kb_fill_continuation.pid" in script
    assert "/health" in script
    assert "/knowledge-base/runtime-health" in script
    assert "-TimeoutSec 60" in script
    assert "real_ev_solutions" in script
    assert "scripts\\audit_remote_solver_bundles.py" in script
    assert "remote_bundles_attention_required=true" in script
    assert "Get-Content -LiteralPath $fillLogFullPath -Tail $TailLines" in script


def test_launchers_persist_background_process_ids():
    api_launcher = (ROOT / "scripts" / "start_decision_api.ps1").read_text(encoding="utf-8")
    fill_launcher = (ROOT / "scripts" / "start_kb_mass_fill.ps1").read_text(encoding="utf-8")

    assert "reports\\decision_api.pid" in api_launcher
    assert "Set-Content -LiteralPath $pidFullPath -Value $process.Id" in api_launcher
    assert "reports\\kb_mass_fill.pid" in fill_launcher
    assert "Set-Content -LiteralPath $pidFullPath -Value $process.Id" in fill_launcher
