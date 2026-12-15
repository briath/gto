from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from app.core.decision_json_smoke import build_decision_json_payload_from_situation
from app.core.decision_response_compact import compact_decision_json_response
from app.core.kb_seed_pack import build_seed_inventory, generate_seed_situations, load_seed_config
from app.core.mass_fill_control import assert_mass_fill_database_url
from app.core.spot_library import build_solution_id
from app.db.repositories import get_solution_record, get_solver_config_version, get_spot_definition, list_spot_pack_items
from app.db.session import DATABASE_URL, SessionLocal, init_db
from app.main import advise_decision_from_json
from app.models.schemas import DecisionJsonRequest, PokerSituation, SolverSettings


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test /decision/from-json against a solved KB spot.")
    parser.add_argument("--config", required=True, help="Seed config path.")
    parser.add_argument("--strict-db", action="store_true", help="Fail unless DATABASE_URL points at Postgres.")
    parser.add_argument("--limit", type=int, default=200, help="Maximum pack items to scan.")
    parser.add_argument("--json", action="store_true", help="Print full machine-readable response.")
    parser.add_argument("--compact", action="store_true", help="Print compact user-facing answer JSON.")
    parser.add_argument("--require-ready", action="store_true", help="Exit non-zero unless a ready library answer is returned.")
    args = parser.parse_args()

    if args.strict_db:
        try:
            assert_mass_fill_database_url(DATABASE_URL)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    config = load_seed_config(args.config)
    generated = generate_seed_situations(config)
    init_db()
    with SessionLocal() as db:
        inventory = build_seed_inventory(db, config, generated_count=len(generated))
        sample = _find_sample(db, inventory.metadata.get("builds", []) if inventory.metadata else [], args.limit)
        if sample is None:
            print(json.dumps({"status": "no_sample", "message": "No usable solved KB spot found."}, indent=2, ensure_ascii=False))
            return 1 if args.require_ready else 0
        payload = build_decision_json_payload_from_situation(
            sample["situation"],
            sample["settings"],
            solver_kind=sample["solver_kind"],
            solver_version=sample["solver_version"],
            config_name="kb-smoke",
        )
        response = advise_decision_from_json(DecisionJsonRequest.model_validate(payload), db)

    body = compact_decision_json_response(response) if args.compact else response.model_dump(mode="json")
    body["_smoke"] = {
        "input_spot_id": sample["spot_id"],
        "input_solution_id": sample["solution_id"],
        "input_quality_status": sample["quality_status"],
        "input_ev_source": sample["ev_source"],
    }
    if args.json or args.compact:
        print(json.dumps(body, indent=2, ensure_ascii=False))
    else:
        print(f"status={body['status']} source={body['source']} confidence={body['confidence']} level={body['confidence_level']}")
        print(f"spot={body.get('spot_id')} solution={body.get('solution_id')}")
        if body.get("best_action"):
            best = body["best_action"]
            print(f"best={best['label']} ev={best['ev_bb']} category={best['category']}")
        print(body.get("summary_ru", ""))
    if args.require_ready and not (body["status"] == "ready" and body["source"] == "library" and body.get("best_action")):
        return 1
    return 0


def _find_sample(db, builds: list[dict], limit: int):
    for build in builds:
        pack_id = build.get("pack_id")
        config_id = build.get("config_id")
        if not pack_id or not config_id:
            continue
        solver_config = get_solver_config_version(db, str(config_id))
        if solver_config is None:
            continue
        scanned = 0
        for item in list_spot_pack_items(db, str(pack_id)):
            if scanned >= limit:
                break
            scanned += 1
            solution = get_solution_record(db, build_solution_id(item.spot_id, str(config_id)))
            if solution is None or solution.status != "done":
                continue
            if solution.ev_source != "texas_solver_action_evs" or solution.quality_status not in {"validated", "warning"}:
                continue
            spot = get_spot_definition(db, item.spot_id)
            if spot is None:
                continue
            return {
                "spot_id": item.spot_id,
                "solution_id": solution.solution_id,
                "quality_status": solution.quality_status,
                "ev_source": solution.ev_source,
                "situation": PokerSituation.model_validate_json(spot.situation_json),
                "settings": SolverSettings.model_validate_json(solver_config.settings_json),
                "solver_kind": solver_config.solver_kind,
                "solver_version": solver_config.solver_version,
            }
    return None


if __name__ == "__main__":
    raise SystemExit(main())
