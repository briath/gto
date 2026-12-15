from pathlib import Path

from app.core.kb_seed_pack import generate_seed_situations, load_seed_config


ROOT = Path(__file__).resolve().parents[3]
TOURNAMENT = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_tournament_1000.json"
MID = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_mid_1000.json"
BALANCED = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_balanced_1000.json"


def test_tournament_mass_pack_has_shallow_and_mid_stack_coverage():
    spots = generate_seed_situations(load_seed_config(str(TOURNAMENT)))

    assert len(spots) == 1000
    assert {spot.tags["stack_depth_bb"] for spot in spots} == {10.0, 15.0, 25.0, 50.0, 80.0}


def test_adjacent_mid_mass_pack_has_distinct_stack_coverage():
    spots = generate_seed_situations(load_seed_config(str(MID)))

    assert len(spots) == 1000
    assert {spot.tags["stack_depth_bb"] for spot in spots} == {12.0, 18.0, 35.0, 45.0, 70.0}


def test_balanced_mass_pack_adds_shallow_to_deep_stack_coverage():
    spots = generate_seed_situations(load_seed_config(str(BALANCED)))

    assert len(spots) == 1000
    assert {spot.tags["stack_depth_bb"] for spot in spots} == {8.0, 20.0, 30.0, 60.0, 100.0}
