from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.solution_quality_repair import repair_solution_quality_for_pack
from app.db.repositories import create_or_update_solution_record, get_solution_record, get_spot_definition, list_spot_pack_items
from app.db.session import SessionLocal
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, PokerSituation, Verdict


def _analysis_for_spot(situation: PokerSituation) -> DecisionAnalysis:
    hero = next(player for player in situation.players if player.seat == situation.hero_seat)
    best = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=3.0,
        label="Bet 3.0",
        ev_bb=1.2,
        profitability_percent=6.0,
        frequency_percent=100.0,
        verdict=Verdict.BEST,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=best,
        legal_actions=[],
        action_evaluations=[best],
        metrics={
            "effective_stack": min(player.stack for player in situation.players),
            "hero_stack_bb": hero.stack / situation.big_blind,
            "pot_bb": situation.pot_size / situation.big_blind,
            "spr": 4.0,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": situation.big_blind,
        },
        confidence=0.9,
        explanation="phase157",
        metadata={
            "solver_kind": "texas_solver",
            "has_real_ev": True,
            "ev_source": "texas_solver_action_evs",
        },
    )


def test_repair_solution_quality_updates_missing_quality_status():
    with SessionLocal() as db:
        config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
        result = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        pack_item = list_spot_pack_items(db, result.pack_id)[0]
        spot = get_spot_definition(db, pack_item.spot_id)
        situation = PokerSituation.model_validate_json(spot.situation_json)
        solution = create_or_update_solution_record(db, spot.spot_id, result.config_id, _analysis_for_spot(situation))

        assert solution.quality_status is None

        summary = repair_solution_quality_for_pack(db, result.pack_id, result.config_id, apply=True)
        repaired = get_solution_record(db, solution.solution_id)

        assert summary["repairable_count"] == 1
        assert summary["repaired_count"] == 1
        assert repaired.quality_status == "validated"
        assert repaired.ev_source == "texas_solver_action_evs"
