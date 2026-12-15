from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_utf8_decision_client_posts_compact_json():
    script = (ROOT / "scripts" / "ask_decision.ps1").read_text(encoding="utf-8")

    assert "[Console]::OutputEncoding" in script
    assert "Get-Content -LiteralPath $fullPath -Raw -Encoding UTF8" in script
    assert "/decision/from-json/compact" in script
    assert "application/json; charset=utf-8" in script
    assert "[System.Text.Encoding]::UTF8.GetString($responseBytes)" in script
