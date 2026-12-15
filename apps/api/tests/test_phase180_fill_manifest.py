import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_mass_fill_manifest_lists_existing_seed_configs():
    manifest = json.loads((ROOT / "config" / "kb_seed" / "mass_fill_plan.json").read_text(encoding="utf-8"))

    assert len(manifest["configs"]) >= 3
    for config_path in manifest["configs"]:
        assert (ROOT / config_path).exists()


def test_fill_plan_loads_manifest_when_configs_are_not_overridden():
    script = (ROOT / "scripts" / "run_mass_seed_fill_plan.ps1").read_text(encoding="utf-8")

    assert 'ManifestPath = "config\\kb_seed\\mass_fill_plan.json"' in script
    assert "$manifest.configs" in script
    assert 'throw "Mass-fill plan has no configs."' in script


def test_fill_launcher_passes_manifest_to_background_plan():
    script = (ROOT / "scripts" / "start_kb_mass_fill.ps1").read_text(encoding="utf-8")

    assert '[string]$ManifestPath = "config\\kb_seed\\mass_fill_plan.json"' in script
    assert '"-ManifestPath"' in script
