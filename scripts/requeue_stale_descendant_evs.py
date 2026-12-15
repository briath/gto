from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.mass_fill_control import assert_mass_fill_database_url
from app.core.stale_descendant_ev_recovery import parse_utc_cutoff, recover_stale_descendant_evs
from app.db.session import DATABASE_URL, SessionLocal, init_db


def main() -> int:
    parser = argparse.ArgumentParser(description="Requeue TexasSolver descendant-node EV rows created before an exporter fix.")
    parser.add_argument("--before", required=True, help="UTC cutoff, for example 2026-06-01T12:03:00Z.")
    parser.add_argument("--apply", action="store_true", help="Persist stale markers and return linked batch items to the queue.")
    parser.add_argument("--allow-sqlite", action="store_true", help="Allow a non-Postgres database for local testing only.")
    args = parser.parse_args()

    if not args.allow_sqlite:
        assert_mass_fill_database_url(DATABASE_URL)
    init_db()
    with SessionLocal() as db:
        report = recover_stale_descendant_evs(db, before=parse_utc_cutoff(args.before), apply=args.apply)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
