from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_runtime_status_includes_colab_performance_report():
    script = (ROOT / "scripts" / "status_pokerbot.ps1").read_text(encoding="utf-8")

    assert 'Write-Output "colab_performance:"' in script
    assert 'scripts\\report_colab_performance.py' in script
