from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_post_fill_training_monitor_waits_for_manifest_completion():
    wait_script = (ROOT / "scripts" / "wait_and_run_post_fill_training_refresh.ps1").read_text(encoding="utf-8")
    start_script = (ROOT / "scripts" / "start_post_fill_training_refresh_monitor.ps1").read_text(encoding="utf-8")
    status_script = (ROOT / "scripts" / "status_pokerbot.ps1").read_text(encoding="utf-8")

    assert "run_post_fill_training_refresh.py" in wait_script
    assert "$exitCode -eq 0" in wait_script
    assert "$exitCode -ne 2" in wait_script
    assert "-WindowStyle Hidden" in start_script
    assert "post_fill_training_refresh" in status_script
