from pathlib import Path

from app.core.kb_runtime_health import build_kb_runtime_health
from app.db.session import SessionLocal


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_mass_1000.json"


def test_kb_runtime_health_reports_database_and_counts():
    with SessionLocal() as db:
        report = build_kb_runtime_health(
            db,
            ROOT,
            database_url="sqlite:///test_pokerbot.db",
            config_paths=[str(CONFIG)],
        )

    assert report["status"] == "healthy"
    assert report["database"]["reachable"] is True
    assert report["database"]["persistent_postgres"] is False
    assert report["counts"]["solutions"] == 0
    assert report["fill"]["totals"]["configs"] == 1
    assert "Runtime database is not Postgres" in report["warnings"][0]
