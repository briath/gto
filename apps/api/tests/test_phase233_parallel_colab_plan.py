from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.parallel_colab_plan import estimate_lane_items, prepare_parallel_colab_plan, status_parallel_colab_plan
from app.db.repositories import list_batch_solve_items
from app.db.session import SessionLocal


def test_parallel_plan_estimates_six_hour_lane_from_smoke_rate():
    assert estimate_lane_items(hours=6, workers=2, seconds_per_item=128, utilization=0.9) == 303


def test_parallel_plan_reserves_non_overlapping_lanes(tmp_path):
    config = load_seed_config("config/kb_seed/btn_vs_bb_flop_seed.json")
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=4)
        plan = prepare_parallel_colab_plan(
            db,
            tmp_path,
            plan_id="test_parallel",
            lane_count=2,
            hours=1,
            workers=1,
            seconds_per_item=1800,
            utilization=1,
            batch_ids=[build.batch_id, build.batch_id],
        )
        items = list_batch_solve_items(db, build.batch_id)

    assert plan["items_per_lane"] == 2
    assert [lane["task_count"] for lane in plan["lanes"]] == [2, 2]
    assert len({lane["bundle_id"] for lane in plan["lanes"]}) == 2
    assert len([item for item in items if item.status == "running"]) == 4


def test_parallel_plan_status_reports_reserved_lanes_and_downloaded_results(tmp_path):
    config = load_seed_config("config/kb_seed/btn_vs_bb_flop_seed.json")
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=4)
        plan = prepare_parallel_colab_plan(
            db,
            tmp_path,
            plan_id="test_parallel_status",
            lane_count=2,
            hours=1,
            workers=1,
            seconds_per_item=1800,
            utilization=1,
            batch_ids=[build.batch_id, build.batch_id],
        )
        first_result = tmp_path / plan["lanes"][0]["expected_result_file"]
        first_result.write_text("{}", encoding="utf-8")
        status = status_parallel_colab_plan(db, tmp_path, tmp_path / "test_parallel_status.plan.json")

    assert status["lane_count"] == 2
    assert status["downloaded_result_count"] == 1
    assert [lane["reserved_count"] for lane in status["lanes"]] == [2, 2]
    assert [lane["result_downloaded"] for lane in status["lanes"]] == [True, False]
