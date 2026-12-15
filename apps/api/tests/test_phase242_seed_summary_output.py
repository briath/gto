from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_seed_cli_supports_compact_summary_output_for_mass_builds():
    script = (ROOT / "scripts" / "seed_kb_mvp.py").read_text(encoding="utf-8")

    assert '"--summary-only"' in script
    assert 'payload["spot_ids"] = []' in script
    assert 'payload["solution_ids"] = []' in script
