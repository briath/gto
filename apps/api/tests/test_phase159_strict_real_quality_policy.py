from app.core.kb_seed_pack import SeedRunResult, _assert_seed_real_quality, load_seed_config, run_seed_pack
from app.db.repositories import create_or_update_solution_record, get_spot_definition, list_spot_pack_items
from app.db.session import SessionLocal
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, PokerSituation, Verdict


def _analysis(situation: PokerSituation, quality_status: str, ev_source: str = "texas_solver_action_evs") -> DecisionAnalysis:
    best = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=3.0,
        label="Bet 3.0",
        ev_bb=1.0,
        profitability_percent=5.0,
        frequency_percent=100.0,
        verdict=Verdict.BEST,
    )
    hero = next(player for player in situation.players if player.seat == situation.hero_seat)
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
        explanation="phase159",
        metadata={
            "solver_kind": "texas_solver",
            "has_real_ev": True,
            "ev_source": ev_source,
            "quality_status": quality_status,
        },
    )


def test_strict_real_quality_accepts_warning_rows_as_usable():
    with SessionLocal() as db:
        config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
        build = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        item = list_spot_pack_items(db, build.pack_id)[0]
        spot = get_spot_definition(db, item.spot_id)
        situation = PokerSituation.model_validate_json(spot.situation_json)
        create_or_update_solution_record(db, item.spot_id, build.config_id, _analysis(situation, "warning"))
        result = SeedRunResult(mode="run-build", scope_id=config["scope_id"], generated_count=1, solver_kind="texas_solver", done_count=1, errors=[])

        _assert_seed_real_quality(db, result, build.pack_id, build.config_id, strict_real=True)

        assert result.failed_count == 0
        assert result.errors
        assert "warning" in result.errors[0]


def test_strict_real_quality_rejects_missing_real_ev():
    with SessionLocal() as db:
        config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
        build = run_seed_pack(db, config, mode="build", limit=1, solver_kind="texas_solver")
        item = list_spot_pack_items(db, build.pack_id)[0]
        spot = get_spot_definition(db, item.spot_id)
        situation = PokerSituation.model_validate_json(spot.situation_json)
        create_or_update_solution_record(db, item.spot_id, build.config_id, _analysis(situation, "validated", ev_source="none"))
        result = SeedRunResult(mode="run-build", scope_id=config["scope_id"], generated_count=1, solver_kind="texas_solver", done_count=1, errors=[])

        _assert_seed_real_quality(db, result, build.pack_id, build.config_id, strict_real=True)

        assert result.failed_count == 1
        assert "failed" in result.errors[0]
