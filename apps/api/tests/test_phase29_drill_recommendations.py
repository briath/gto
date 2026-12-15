from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_config(name="phase29"):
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


def create_pack(name="phase29"):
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
            "max_boards": 2,
            "max_runouts_per_board": 1,
            "hands_per_board": 2,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
    )
    assert response.status_code == 200
    return response.json()


def create_pack_mark(pack, item_index=0, mark_type="review"):
    response = client.post(
        "/study-marks",
        json={
            "spot_id": pack["items"][item_index]["spot_id"],
            "config_id": pack["pack"]["config_id"],
            "mark_type": mark_type,
            "note": f"phase29 {mark_type}",
        },
    )
    assert response.status_code == 200
    return response.json()


def load_recommendations(payload=None):
    request = {
        "period": "30d",
        "mark_types": ["mistake", "hard", "review", "favorite"],
        "streets": [],
        "action_lines": [],
        "range_profiles": [],
        "include_done": False,
        "limit": 20,
    }
    if payload:
        request.update(payload)
    response = client.post("/study-review/drills/recommendations", json=request)
    assert response.status_code == 200
    return response.json()


def test_drill_recommendations_prioritize_mistakes_and_include_detail():
    pack = create_pack("phase29 priority")
    review = create_pack_mark(pack, 0, "review")
    mistake = create_pack_mark(pack, 1, "mistake")

    body = load_recommendations({"mark_types": ["mistake", "review"]})

    assert body["total_count"] >= 2
    assert body["items"][0]["mark_id"] == mistake["id"]
    assert body["items"][0]["priority_score"] > next(item["priority_score"] for item in body["items"] if item["mark_id"] == review["id"])
    assert body["items"][0]["detail"]["spot"]["spot_id"] == mistake["spot_id"]
    assert body["reason_summary"]["mistake"] >= 1


def test_drill_recommendations_exclude_archived_and_done_by_default():
    pack = create_pack("phase29 exclude")
    archived = create_pack_mark(pack, 0, "hard")
    done = create_pack_mark(pack, 1, "hard")
    client.post(f"/study-review/{archived['id']}/action", json={"action": "archive"})
    client.post(f"/study-review/{done['id']}/action", json={"action": "done"})

    body = load_recommendations({"mark_types": ["hard"]})
    mark_ids = {item["mark_id"] for item in body["items"]}

    assert archived["id"] not in mark_ids
    assert done["id"] not in mark_ids

    with_done = load_recommendations({"mark_types": ["hard"], "include_done": True})
    with_done_ids = {item["mark_id"] for item in with_done["items"]}
    assert done["id"] in with_done_ids
    assert archived["id"] not in with_done_ids


def test_drill_recommendations_use_again_events_and_leak_context():
    pack = create_pack("phase29 again leak")
    hard = create_pack_mark(pack, 0, "hard")
    client.post(f"/study-review/{hard['id']}/action", json={"action": "again"})

    body = load_recommendations({"mark_types": ["hard"], "streets": ["turn"]})
    item = next(row for row in body["items"] if row["mark_id"] == hard["id"])

    assert item["due_now"] is True
    assert item["action_line"] == "turn_barrel"
    assert item["range_profile"] == "btn_vs_bb_srp_turn_after_cbet_call"
    assert "Again" in item["reason"]
    assert body["reason_summary"]["again"] >= 1
    assert body["reason_summary"]["leak_group"] >= 1


def test_drill_recommendations_limit_and_empty_state():
    pack = create_pack("phase29 limit")
    create_pack_mark(pack, 0, "review")
    create_pack_mark(pack, 1, "review")

    limited = load_recommendations({"mark_types": ["review"], "limit": 1})
    empty = load_recommendations({"mark_types": ["review"], "streets": ["river"]})

    assert limited["total_count"] >= 2
    assert len(limited["items"]) == 1
    assert empty["total_count"] == 0
    assert empty["items"] == []
