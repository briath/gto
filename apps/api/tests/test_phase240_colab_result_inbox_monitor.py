from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_colab_result_inbox_monitor_is_hidden_and_visible_in_runtime_status():
    watch_script = (ROOT / "scripts" / "watch_colab_result_inbox.ps1").read_text(encoding="utf-8")
    start_script = (ROOT / "scripts" / "start_colab_result_inbox_monitor.ps1").read_text(encoding="utf-8")
    status_script = (ROOT / "scripts" / "status_pokerbot.ps1").read_text(encoding="utf-8")

    assert "ingest_colab_result_inbox.py" in watch_script
    assert "Start-Sleep -Seconds $PollSeconds" in watch_script
    assert "-WindowStyle Hidden" in start_script
    assert "colab_result_inbox" in status_script
