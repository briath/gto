from app.core.kb_seed_pack import estimate_seed_situation_count, load_seed_config, run_seed_pack
from app.core.mass_fill_control import build_mass_fill_status
from app.db.session import SessionLocal


def test_generated_mass_pack_count_is_estimated_without_building_situations():
    config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")

    assert estimate_seed_situation_count(config) == 1000


def test_mass_fill_status_uses_bulk_inventory_for_existing_pack():
    path = "config/kb_seed/btn_vs_bb_flop_mass_1000.json"
    config = load_seed_config(path)
    with SessionLocal() as db:
        run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        report = build_mass_fill_status(db, path)

    assert report.generated_count == 1000
    assert report.planned_count == 1
