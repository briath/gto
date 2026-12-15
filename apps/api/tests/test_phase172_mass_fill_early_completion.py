from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_mass_fill_worker_skips_empty_chunks_after_config_completion():
    script = (ROOT / "scripts" / "run_mass_seed_fill.ps1").read_text(encoding="utf-8")

    assert "--allow-failures" in script
    assert "$status.totals.queued_count -eq 0" in script
    assert "$status.totals.running_count -eq 0" in script
    assert "$status.totals.failed_count -eq 0" in script
    assert "skipping remaining empty chunks" in script
