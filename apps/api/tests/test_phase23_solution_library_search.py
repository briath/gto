import json

from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import ActionEvaluation, DecisionAnalysis, LegalActionType, SolverSettings, Verdict


client = TestClient(app)


def create_config(name="phase23"):
    response = client.post(
        "/spot-library/configs",
        json={
            "settings": {
                "ip_range": "AA,AKs",
                "oop_range": "QQ,JTs",
                "bet_sizes": [0.33],
                "raise_sizes": [2.5],
                "max_iteration": 10,
            },
            "name": name,
            "solver_kind": "fake_external_solver",
        },
    )
    assert response.status_code == 200
    return response.json()


def create_pack(name="phase23 pack"):
    config = create_config(name)
    response = client.post(
        "/spot-packs/generate",
        json={
            "name": name,
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair", "air"],
            "runout_textures": ["overcard"],
            "max_boards": 4,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
    )
    assert response.status_code == 200
    return response.json()


def analysis_payload():
    best = ActionEvaluation(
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
        recommended_action=best,
        legal_actions=[],
        action_evaluations=[check, best],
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
        explanation="phase 23",
        metadata={
            "quality_status": "validated",
            "node_path": "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN",
            "ev_source": "texas_solver_action_evs",
            "run_dir": "solver_runs/phase23",
        },
    ).model_dump(mode="json")


def save_solution_for_first_item(pack_summary):
    pack = pack_summary["pack"]
    item = pack_summary["items"][0]
    spot = client.get(f"/spot-library/spots/{item['spot_id']}").json()
    configs = client.get("/spot-library/configs").json()
    config = next(row for row in configs if row["config_id"] == pack["config_id"])
    saved = client.post(
        "/spot-library/save-current",
        json={
            "situation": json.loads(spot["situation_json"]),
            "settings": json.loads(config["settings_json"]),
            "analysis": analysis_payload(),
            "solver_kind": config["solver_kind"],
            "solver_version": config["solver_version"],
            "config_name": "phase23 solved",
        },
    )
    assert saved.status_code == 200
    return item, saved.json()


def test_search_returns_unsolved_pack_items_and_filters_by_context():
    pack = create_pack("phase23 unsolved")
    response = client.post(
        "/spot-library/search",
        json={
            "street": "turn",
            "position_family": "BTN_vs_BB",
            "action_line_tags": ["turn_barrel"],
            "range_profile_ids": ["btn_vs_bb_srp_turn_after_cbet_call"],
            "solved_status": "unsolved",
            "limit": 10,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] >= pack["pack"]["total_count"]
    assert body["items"]
    assert all(item["status"] != "done" for item in body["items"])
    assert all(item["range_profile"] == "btn_vs_bb_srp_turn_after_cbet_call" for item in body["items"])


def test_search_returns_solved_summary_after_solution_is_saved():
    pack = create_pack("phase23 solved")
    _, saved = save_solution_for_first_item(pack)

    response = client.post(
        "/spot-library/search",
        json={
            "street": "turn",
            "action_line_tags": ["turn_barrel"],
            "range_profile_ids": ["btn_vs_bb_srp_turn_after_cbet_call"],
            "solved_status": "solved",
            "quality_status": "validated",
            "limit": 20,
        },
    )

    assert response.status_code == 200
    item = next(row for row in response.json()["items"] if row["solution_id"] == saved["solution"]["solution_id"])
    assert item["recommended_action"] == "Bet 4.5"
    assert item["recommended_frequency_percent"] == 65.0
    assert item["best_ev_bb"] == 2.4
    assert item["ev_source"] == "texas_solver_action_evs"
    assert item["quality_status"] == "validated"
    assert item["top_actions"][0]["label"] == "Bet 4.5"


def test_search_pagination_and_node_path_filter():
    create_pack("phase23 pagination")
    node_path = "BTN_open_BB_call__flop_cbet33_call__turn_check_to_BTN"
    first = client.post("/spot-library/search", json={"node_path": node_path, "limit": 1, "offset": 0})
    second = client.post("/spot-library/search", json={"node_path": node_path, "limit": 1, "offset": 1})

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["limit"] == 1
    assert first.json()["total_count"] >= 2
    assert len(first.json()["items"]) == 1
    assert len(second.json()["items"]) == 1
