import json
from pathlib import Path

import pytest

from app.core.kb_seed_pack import generate_seed_situations, load_seed_config
from app.core.spot_library import build_spot_id


ROOT = Path(__file__).resolve().parents[3]
CONFIG_DIR = ROOT / "config" / "kb_seed"
PAIRS = [
    ("btn_vs_bb_flop_donk33_tournament_1000.json", "btn_vs_bb_flop_donk33_expansion_1000.json"),
    ("bb_vs_btn_flop_facing_cbet33_tournament_1000.json", "bb_vs_btn_flop_facing_cbet33_expansion_1000.json"),
    ("bb_vs_btn_flop_facing_cbet75_tournament_1000.json", "bb_vs_btn_flop_facing_cbet75_expansion_1000.json"),
    ("btn_vs_bb_flop_donk75_tournament_1000.json", "btn_vs_bb_flop_donk75_expansion_1000.json"),
]


@pytest.mark.parametrize(("original_name", "expansion_name"), PAIRS)
def test_adjacent_branch_expansion_adds_1000_non_overlapping_spots(original_name, expansion_name):
    original = generate_seed_situations(load_seed_config(str(CONFIG_DIR / original_name)))
    expansion = generate_seed_situations(load_seed_config(str(CONFIG_DIR / expansion_name)))
    original_ids = {build_spot_id(spot.situation) for spot in original}
    expansion_ids = {build_spot_id(spot.situation) for spot in expansion}

    assert len(expansion) == 1000
    assert len(expansion_ids) == 1000
    assert not original_ids.intersection(expansion_ids)


def test_mass_fill_manifest_targets_14000_reviewed_spots():
    manifest = json.loads((CONFIG_DIR / "mass_fill_plan.json").read_text(encoding="utf-8"))
    assert len(manifest["configs"]) == 14
