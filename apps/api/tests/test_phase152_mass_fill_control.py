import json
import subprocess
import sys
from pathlib import Path

import pytest

from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.core.mass_fill_control import assert_mass_fill_database_url, build_mass_fill_plan, build_mass_fill_report
from app.db.session import SessionLocal


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_1000.json"


def test_mass_fill_database_guard_blocks_sqlite():
    with pytest.raises(ValueError, match="SQLite"):
        assert_mass_fill_database_url("sqlite:///./pokerbot.db")


def test_mass_fill_database_guard_accepts_postgres():
    assert_mass_fill_database_url("postgresql+psycopg2://pokerbot:pokerbot@127.0.0.1:5433/pokerbot")


def test_mass_fill_report_tracks_seed_build_counts():
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        run_seed_pack(db, config, mode="build", limit=5, solver_kind="texas_solver")
        report = build_mass_fill_report(db, ROOT, [str(CONFIG)])

    assert report["totals"]["configs"] == 1
    assert report["totals"]["planned_count"] == 5
    assert report["totals"]["queued_count"] == 5
    assert report["totals"]["usable_count"] == 0
    assert report["configs"][0]["scope_id"] == "btn_vs_bb_flop_mass_1000_v1"
    assert report["configs"][0]["coverage"]["stack_depth_bb"] == {"20": 5}
    assert report["plan"]["next_action"] == "continue_solving"


def test_mass_fill_status_cli_outputs_json():
    completed = subprocess.run(
        [sys.executable, "scripts/kb_mass_fill_status.py", "--config", str(CONFIG), "--json"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["totals"]["configs"] == 1
    assert body["configs"][0]["scope_id"] == "btn_vs_bb_flop_mass_1000_v1"
    assert body["plan"]["next_scope_id"] == "btn_vs_bb_flop_mass_1000_v1"


def test_mass_fill_status_cli_allow_failures_flag_is_supported():
    completed = subprocess.run(
        [sys.executable, "scripts/kb_mass_fill_status.py", "--config", str(CONFIG), "--json", "--allow-failures"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["totals"]["configs"] == 1


def test_mass_fill_plan_selects_first_actionable_config():
    report = {
        "configs": [
            {
                "config_path": "first.json",
                "scope_id": "first",
                "generated_count": 100,
                "planned_count": 100,
                "done_count": 100,
                "failed_count": 0,
                "queued_count": 0,
                "running_count": 0,
                "progress_percent": 100.0,
            },
            {
                "config_path": "second.json",
                "scope_id": "second",
                "generated_count": 100,
                "planned_count": 0,
                "done_count": 0,
                "failed_count": 0,
                "queued_count": 0,
                "running_count": 0,
                "progress_percent": 0.0,
            },
        ]
    }

    plan = build_mass_fill_plan(report)

    assert plan["next_config_path"] == "second.json"
    assert plan["next_action"] == "create_build"
    assert plan["items"][0]["fill_status"] == "complete"
    assert plan["items"][1]["fill_status"] == "not_started"
