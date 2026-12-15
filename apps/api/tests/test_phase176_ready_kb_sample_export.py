import json

from app.core.kb_sample_export import export_ready_decision_json_samples
from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.db.repositories import create_or_update_solution_record, get_spot_definition, list_spot_pack_items
from app.db.session import SessionLocal
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, PokerSituation, Verdict


def test_export_ready_kb_sample_creates_external_json(tmp_path):
    with SessionLocal() as db:
        config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
        build = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        item = list_spot_pack_items(db, build.pack_id)[0]
        spot = get_spot_definition(db, item.spot_id)
        situation = PokerSituation.model_validate_json(spot.situation_json)
        action = ActionEvaluation(
            action_type=LegalActionType.CHECK,
            amount=0,
            label="Check",
            ev_bb=0.2,
            profitability_percent=1.0,
            frequency_percent=100.0,
            verdict=Verdict.BEST,
        )
        analysis = DecisionAnalysis(
            source="solver",
            recommended_action=action,
            legal_actions=[],
            action_evaluations=[action],
            metrics={
                "effective_stack": 20.0,
                "hero_stack_bb": 20.0,
                "pot_bb": situation.pot_size,
                "spr": 4.0,
                "amount_to_call": 0.0,
                "pot_odds": None,
                "min_raise": 1.0,
            },
            confidence=0.9,
            explanation="phase176",
            metadata={"quality_status": "validated", "ev_source": "texas_solver_action_evs"},
        )
        create_or_update_solution_record(db, item.spot_id, build.config_id, analysis)

        report = export_ready_decision_json_samples(
            db,
            pack_id=build.pack_id,
            config_id=build.config_id,
            target_dir=tmp_path,
            limit=1,
        )

    assert report["exported_count"] == 1
    payload = json.loads((tmp_path / f"{item.spot_id}.json").read_text(encoding="utf-8"))
    assert payload["hero"]["cards"] == situation.hero_cards
    assert payload["board"] == situation.board_cards
    assert payload["allow_similar"] is False
    assert payload["auto_queue"] is False
