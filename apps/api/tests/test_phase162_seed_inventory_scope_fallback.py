import json

from app.core.kb_seed_pack import build_seed_inventory, load_seed_config, run_seed_pack
from app.db.repositories import get_knowledge_base_build, update_knowledge_base_build
from app.db.session import SessionLocal


def test_seed_inventory_finds_build_by_scope_when_coverage_metadata_is_replaced():
    with SessionLocal() as db:
        config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
        result = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        build = get_knowledge_base_build(db, result.build_id)
        build.coverage_json = json.dumps({"planned_count": 1, "source": "coverage_recalculation"})
        db.commit()

        inventory = build_seed_inventory(db, config, generated_count=1000)

    assert inventory.build_id == result.build_id
    assert inventory.created_spots_count == 1


def test_seed_inventory_ignores_archived_builds():
    with SessionLocal() as db:
        config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
        result = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        build = get_knowledge_base_build(db, result.build_id)
        update_knowledge_base_build(db, build, status="archived", is_archived=1)

        inventory = build_seed_inventory(db, config, generated_count=1000)

    assert inventory.build_id is None
    assert inventory.created_spots_count == 0
