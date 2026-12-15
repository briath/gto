from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_config(name="phase28"):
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


def create_pack_mark(mark_type="mistake", name="phase28"):
    config = create_config(name)
    generated = client.post(
        "/spot-packs/generate",
        json={
            "name": name,
            "position_family": "BTN_vs_BB",
            "street": "turn",
            "config_id": config["config_id"],
            "board_textures": ["dry"],
            "hero_buckets": ["top_pair"],
            "runout_textures": ["overcard"],
            "max_boards": 1,
            "max_runouts_per_board": 1,
            "hands_per_board": 1,
            "action_line_template_id": "turn_barrel_after_flop_call",
            "range_profile_id": "btn_vs_bb_srp_turn_after_cbet_call",
        },
    )
    assert generated.status_code == 200
    pack = generated.json()
    item = pack["items"][0]
    mark = client.post(
        "/study-marks",
        json={
            "spot_id": item["spot_id"],
            "config_id": pack["pack"]["config_id"],
            "mark_type": mark_type,
            "note": "phase28 analytics",
        },
    )
    assert mark.status_code == 200
    return mark.json()


def test_review_actions_feed_period_action_counts():
    mark = create_pack_mark("mistake", "phase28 events")

    for action in ["again", "later", "done", "archive"]:
        response = client.post(f"/study-review/{mark['id']}/action", json={"action": action})
        assert response.status_code == 200

    today = datetime.utcnow().date().isoformat()
    progress = client.post(
        "/study-review/progress",
        json={
            "period": "custom",
            "date_from": today,
            "date_to": today,
            "mark_types": ["mistake"],
            "statuses": ["archived"],
        },
    )

    assert progress.status_code == 200
    body = progress.json()
    assert body["period_label"] == "custom"
    assert body["again_count"] >= 1
    assert body["later_count"] >= 1
    assert body["done_action_count"] >= 1
    assert body["archive_action_count"] >= 1
    assert body["reviewed_in_period"] >= 3
    assert body["again_rate"] > 0
    assert body["daily_review_counts"][today] >= 3


def test_progress_ratios_and_leak_breakdown_use_pack_context():
    mark = create_pack_mark("hard", "phase28 leak breakdown")
    client.post(f"/study-review/{mark['id']}/action", json={"action": "again"})

    progress = client.post(
        "/study-review/progress",
        json={
            "period": "30d",
            "mark_types": ["hard"],
            "statuses": ["open"],
        },
    )

    assert progress.status_code == 200
    body = progress.json()
    assert body["hard_mistake_share"] > 0
    assert body["due_open_ratio"] > 0
    assert body["leak_breakdown"]
    assert any(item["range_profile"] == "btn_vs_bb_srp_turn_after_cbet_call" for item in body["leak_breakdown"])
    assert any(item["action_line"] == "turn_barrel" for item in body["leak_breakdown"])


def test_progress_custom_future_period_returns_zero_state():
    progress = client.post(
        "/study-review/progress",
        json={
            "period": "custom",
            "date_from": "2999-01-01",
            "date_to": "2999-01-01",
            "mark_types": ["review", "hard", "mistake", "favorite"],
            "statuses": [],
        },
    )

    assert progress.status_code == 200
    body = progress.json()
    assert body["total_marks"] == 0
    assert body["reviewed_in_period"] == 0
    assert body["leak_breakdown"] == []
    assert body["again_rate"] == 0.0
