from pathlib import Path

from app.core.mass_fill_control import discover_seed_config_paths


ROOT = Path(__file__).resolve().parents[3]


def test_seed_config_discovery_skips_mass_fill_manifest():
    paths = discover_seed_config_paths(ROOT)
    names = {path.name for path in paths}

    assert "mass_fill_plan.json" not in names
    assert "btn_vs_bb_flop_mass_1000.json" in names
