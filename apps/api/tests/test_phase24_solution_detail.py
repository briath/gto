import json

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, Verdict


client = TestClient(app)


def create_config(name="phase24"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": {
                "ip_range": "AA,AKs",
                "oop_range": "QQ,JTs",
                "bet_sizes": [0.33],
                "raise_sizes": [2.5],
                "accuracy": 0.02,
                "max_iteration": 10,
                "threads": 2,
            },
            "name": name,
            "solver_kind": "fake_external_solver",
        },
    )
    assert response.status_code == 200
    return response.json()


def create_pack(name="phase24 pack"):
    config = create_config(name)
    response = client.post(
        "/spot-packs/generate",
        json={
            "name": name,
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair"],
            "runout_textures": ["overcard"],
            "max_boards": 2,
            "max_runouts_per_board": 1,
            "hands_per_board": 1,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
    )
    assert response.status_code == 200
    return response.json()


def analysis_payload():
    bet = ActionEvaluation(
        action_type=LegalActionType.BET,
        amount=4.5,
        label="Bet 4.5",
        ev_bb=2.4,
        profitability_percent=12.0,
        frequency_percent=65.0,
        verdict=Verdict.BEST,
    )
    check = ActionEvaluation(
        action_type=LegalActionType.CHECK,
        amount=0,
        label="Check",
        ev_bb=0.4,
        profitability_percent=2.0,
        frequency_percent=35.0,
        verdict=Verdict.PLUS_EV,
    )
    return DecisionAnalysis(
        source="solver",
        recommended_action=bet,
        legal_actions=[],
        action_evaluations=[bet, check],
        metrics={
            "effective_stack": 28.0,
            "hero_stack_bb": 32.0,
            "pot_bb": 10.8,
            "spr": 2.6,
            "amount_to_call": 0.0,
            "pot_odds": None,
            "min_raise": 1.0,
        },
        confidence=0.91,
        explanation="phase 24",
        metadata={
            "quality_status": "validated",
            "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
            "ev_source": "texas_solver_action_evs",
            "run_dir": "solver_runs/phase24",
        },
    ).model_dump(mode="json")


def save_solution(pack_summary):
    pack = pack_summary["pack"]
    item = pack_summary["items"][0]
    spot = client.get(f"/spot-library/spots/{item['spot_id']}").json()
    config = next(row for row in client.get("/spot-library/configs").json() if row["config_id"] == pack["config_id"])
    saved = client.post(
        "/spot-library/save-current",
        json={
            "situation": json.loads(spot["situation_json"]),
            "settings": json.loads(config["settings_json"]),
            "analysis": analysis_payload(),
            "solver_kind": config["solver_kind"],
            "solver_version": config["solver_version"],
            "config_name": "phase24 solved",
        },
    )
    assert saved.status_code == 200
    return item, saved.json()


def test_solution_detail_returns_analysis_context_and_settings():
    pack = create_pack("phase24 solved")
    _, saved = save_solution(pack)

    response = client.get(f"/spot-library/solutions/{saved['solution']['solution_id']}/detail")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["solution"]["solution_id"] == saved["solution"]["solution_id"]
    assert body["recommended_action"]["label"] == "Bet 4.5"
    assert len(body["action_evaluations"]) == 2
    assert body["pack_context"]["pack_id"] == pack["pack"]["pack_id"]
    assert body["pack_context"]["tags"]["range_profile"] == "btn_vs_bb_srp_turn_after_cbet_call"
    assert body["settings"]["max_iteration"] == 10
    assert body["quality_status"] == "validated"
    assert body["ev_source"] == "texas_solver_action_evs"


def test_spot_detail_returns_unsolved_context():
    pack = create_pack("phase24 unsolved")
    item = pack["items"][0]

    response = client.get(f"/spot-library/spots/{item['spot_id']}/detail", params={"config_id": pack["pack"]["config_id"]})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "unsolved"
    assert body["solution"] is None
    assert body["analysis"] is None
    assert body["pack_context"]["pack_name"] == "phase24 unsolved"
    assert body["range_profile"] == "btn_vs_bb_srp_turn_after_cbet_call"


def test_solution_detail_returns_404_for_unknown_records():
    missing_solution = client.get("/spot-library/solutions/not_real/detail")
    missing_spot = client.get("/spot-library/spots/not_real/detail", params={"config_id": "config_missing"})

    assert missing_solution.status_code == 404
    assert missing_spot.status_code == 404
