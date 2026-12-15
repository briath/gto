from app.core.decision_json_adapter import parse_decision_json
from app.core.decision_json_smoke import build_decision_json_payload_from_situation
from app.core.kb_seed_pack import generate_seed_situations, load_seed_config
from app.models.schemas import SolverSettings


def test_build_decision_json_payload_from_seed_situation_roundtrips():
    config = load_seed_config("config/kb_seed/btn_vs_bb_flop_mass_1000.json")
    seed = generate_seed_situations(config)[0]
    settings = SolverSettings()

    payload = build_decision_json_payload_from_situation(
        seed.situation,
        settings,
        solver_kind="texas_solver",
        solver_version="test",
    )
    parsed = parse_decision_json(payload)

    assert parsed.valid is True
    assert parsed.situation is not None
    assert parsed.situation.hero_cards == seed.situation.hero_cards
    assert parsed.situation.board_cards == seed.situation.board_cards
    assert parsed.situation.hero_seat == seed.situation.hero_seat
    assert payload["solver_kind"] == "texas_solver"
    assert payload["allow_mock_fallback"] is False
    assert payload["auto_queue"] is False
