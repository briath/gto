from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
from urllib import request


DEFAULT_FIXTURE_TEST = "apps/api/tests/test_advice_smoke_fixtures.py"
DEFAULT_FIXTURE_DIR = Path("apps/api/tests/fixtures/advice_smoke")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run /decision/advice quality gate.")
    parser.add_argument("--api-base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--skip-api", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--require-fixtures", action="store_true")
    parser.add_argument("--seed-setup-fixtures", action="store_true")
    parser.add_argument("--cleanup-seeded-fixtures", action="store_true")
    parser.add_argument("--cleanup-mode", choices=["delete_seeded", "archive_seeded", "noop"], default="delete_seeded")
    parser.add_argument("--cleanup-tag", default="advice_quality_gate")
    parser.add_argument("--debug-token", default=os.getenv("DEBUG_ADVICE_FIXTURE_TOKEN"))
    parser.add_argument("--fetch-debug-audit", action="store_true")
    parser.add_argument("--history-json", default="reports/advice_quality_gate_history.json")
    parser.add_argument("--append-history", action="store_true")
    parser.add_argument("--history-limit", type=int, default=50)
    parser.add_argument("--compare-history", action="store_true")
    parser.add_argument("--history-guard", action="store_true")
    parser.add_argument("--history-guard-mode", choices=["warn", "fail"], default="warn")
    parser.add_argument("--max-fixture-failed-delta", type=int, default=0)
    parser.add_argument("--max-api-failed-delta", type=int, default=0)
    parser.add_argument("--max-fixture-skipped-delta", type=int, default=0)
    parser.add_argument("--max-audit-failure-count", type=int, default=0)
    parser.add_argument("--max-cleanup-failure-count", type=int, default=0)
    parser.add_argument("--forbid-audit-status", action="append", default=[])
    parser.add_argument("--report-json")
    parser.add_argument("--report-md")
    parser.add_argument("--pytest-args", default="")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        if args.dry_run:
            report = build_dry_run_report(args)
            attach_history_state(report, args, append=False)
            apply_history_guard(report, args)
            write_reports(report, args.report_json, args.report_md)
            print(render_summary(report))
            return 0
        fixture = run_fixture_tests(args.pytest_args, args.require_fixtures)
        seed_run_id = f"advice_gate_{uuid.uuid4().hex[:12]}"
        api = None if args.skip_api else run_api_smoke(
            args.api_base_url,
            seed_setup_fixtures=args.seed_setup_fixtures,
            cleanup_seeded_fixtures=args.cleanup_seeded_fixtures,
            cleanup_mode=args.cleanup_mode,
            cleanup_tag=args.cleanup_tag,
            debug_token=args.debug_token,
            fetch_debug_audit=args.fetch_debug_audit,
            seed_run_id=seed_run_id,
        )
        report = build_report(fixture, api, args)
        status = calculate_status(report)
        report["status"] = status["status"]
        report["exit_code"] = status["exit_code"]
        attach_history_state(report, args, append=False)
        apply_history_guard(report, args)
        if args.append_history:
            append_history(args.history_json, build_history_entry(report), int(args.history_limit))
            report.setdefault("history", {})["appended"] = True
        write_reports(report, args.report_json, args.report_md)
        print(render_summary(report))
        return int(report["exit_code"])
    except Exception as exc:
        report = {"status": "ERROR", "exit_code": 2, "generated_at": datetime.utcnow().isoformat(), "error": str(exc)}
        write_reports(report, args.report_json, args.report_md)
        print(f"Advice quality gate error: {exc}", file=sys.stderr)
        return 2


def fixture_paths() -> List[Path]:
    if not DEFAULT_FIXTURE_DIR.exists():
        return []
    return sorted(DEFAULT_FIXTURE_DIR.glob("*.json"))


def fixture_files_exist() -> bool:
    return bool(fixture_paths())


def load_fixture(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def setup_dependent_case_ids() -> List[str]:
    return [load_fixture(path).get("case_id", path.stem) for path in fixture_paths() if "setup_solution" in load_fixture(path)]


def fixture_test_command(pytest_args: str = "") -> List[str]:
    command = [sys.executable, "-m", "pytest", DEFAULT_FIXTURE_TEST, "-q"]
    if pytest_args:
        command.extend(pytest_args.split())
    return command


def run_fixture_tests(pytest_args: str = "", require_fixtures: bool = False) -> Dict[str, Any]:
    if not fixture_files_exist():
        if require_fixtures:
            return {"exit_code": 1, "stdout_tail": "No advice smoke fixtures and --require-fixtures was set.", "passed": 0, "failed": 1, "skipped": 0}
        return {"exit_code": 0, "stdout_tail": "No advice smoke fixtures; skipped fixture pytest.", "passed": 0, "failed": 0, "skipped": 1}
    completed = subprocess.run(fixture_test_command(pytest_args), capture_output=True, text=True)
    output = "\n".join(part for part in [completed.stdout, completed.stderr] if part)
    return {"exit_code": completed.returncode, "stdout_tail": "\n".join(output.splitlines()[-40:]), **parse_pytest_counts(output)}


def run_api_smoke(
    api_base_url: str,
    seed_setup_fixtures: bool = False,
    cleanup_seeded_fixtures: bool = False,
    cleanup_mode: str = "delete_seeded",
    cleanup_tag: str = "advice_quality_gate",
    debug_token: Optional[str] = None,
    fetch_debug_audit: bool = False,
    seed_run_id: Optional[str] = None,
) -> Dict[str, Any]:
    items = []
    skipped_setup = []
    seed_failures = []
    seeded = []
    cleanup_results = []
    cleanup_failures = []
    seed_run_id = seed_run_id or f"advice_gate_{uuid.uuid4().hex[:12]}"
    for path in fixture_paths():
        data = load_fixture(path)
        if "setup_solution" in data:
            if not seed_setup_fixtures:
                skipped_setup.append(data.get("case_id", path.stem))
                continue
            seed_result = seed_setup_fixture(api_base_url, data, seed_run_id=seed_run_id, cleanup_tag=cleanup_tag, debug_token=debug_token)
            if not seed_result.get("ok"):
                seed_failures.append(seed_result)
                items.append({"case_id": data.get("case_id", path.stem), "ok": False, "error": seed_result.get("error", "seed failed")})
                continue
            seeded.append(seed_result)
        if data.get("api_smoke") is False:
            if "setup_solution" not in data:
                continue
        expected = data["expected"]
        try:
            body = post_json(f"{api_base_url.rstrip('/')}/decision/advice", data["request"])
            ok = body.get("status") == expected.get("status") and body.get("source") == expected.get("source")
            if expected.get("requires_best_action"):
                ok = ok and body.get("best_action") is not None
            else:
                ok = ok and body.get("best_action") is None
            items.append({"case_id": data["case_id"], "ok": bool(ok), "status": body.get("status"), "source": body.get("source")})
        except Exception as exc:
            items.append({"case_id": data.get("case_id", path.stem), "ok": False, "error": str(exc)})
    failed = [item for item in items if not item.get("ok")]
    if cleanup_seeded_fixtures:
        for item in seeded:
            if item.get("status") == "already_exists":
                continue
            cleanup = cleanup_seeded_fixture(api_base_url, item, cleanup_mode, seed_run_id, cleanup_tag, debug_token)
            cleanup_results.append(cleanup)
            if not cleanup.get("ok"):
                cleanup_failures.append(cleanup)
    audit = fetch_advice_fixture_audit(api_base_url, seed_run_id, debug_token) if fetch_debug_audit else {"enabled": False, "events": [], "event_count": 0, "warnings": []}
    return {
        "exit_code": 1 if failed or seed_failures or cleanup_failures else 0,
        "total": len(items),
        "passed": len(items) - len(failed),
        "failed": len(failed),
        "items": items,
        "seed_run_id": seed_run_id,
        "seed_enabled": bool(seed_setup_fixtures),
        "seeded_count": len(seeded),
        "seeded_items": seeded,
        "seeded_solution_ids": [item.get("solution_id") for item in seeded if item.get("solution_id")],
        "seed_failures": seed_failures,
        "cleanup_enabled": bool(cleanup_seeded_fixtures),
        "cleanup_mode": cleanup_mode,
        "cleanup_tag": cleanup_tag,
        "debug_token_configured": bool(debug_token),
        "audit_lookup_enabled": bool(fetch_debug_audit),
        "audit_event_count": int(audit.get("event_count", 0)),
        "audit_summary": audit.get("summary", {}),
        "audit_events_summary": audit.get("events", []),
        "audit_warnings": audit.get("warnings", []),
        "cleanup_count": len(cleanup_results),
        "cleanup_results": cleanup_results,
        "cleanup_failures": cleanup_failures,
        "skipped_setup_dependent_count": len(skipped_setup),
        "skipped_setup_dependent_case_ids": skipped_setup,
    }


def seed_setup_fixture(
    api_base_url: str,
    fixture: Dict[str, Any],
    seed_run_id: str,
    cleanup_tag: str = "advice_quality_gate",
    debug_token: Optional[str] = None,
) -> Dict[str, Any]:
    setup = fixture["setup_solution"]
    analysis = {key: value for key, value in setup.items() if key != "situation"}
    payload = {
        "case_id": fixture.get("case_id"),
        "seed_run_id": seed_run_id,
        "cleanup_tag": cleanup_tag,
        "situation": setup.get("situation") or fixture["request"]["situation"],
        "settings": fixture["request"]["settings"],
        "solver_kind": fixture["request"].get("solver_kind", "texas_solver"),
        "solver_version": fixture["request"].get("solver_version"),
        "config_name": fixture["request"].get("config_name", "advice_smoke"),
        "analysis": analysis,
    }
    try:
        body = post_debug_json(f"{api_base_url.rstrip('/')}/debug/advice-fixture-seed", payload, debug_token)
        return {
            "ok": True,
            "case_id": fixture.get("case_id"),
            "spot_id": body.get("spot_id"),
            "solution_id": body.get("solution_id"),
            "config_id": body.get("config_id"),
            "status": body.get("status"),
            "seed_run_id": seed_run_id,
        }
    except Exception as exc:
        return {"ok": False, "case_id": fixture.get("case_id"), "error": str(exc)}


def cleanup_seeded_fixture(
    api_base_url: str,
    seeded_item: Dict[str, Any],
    cleanup_mode: str,
    seed_run_id: str,
    cleanup_tag: str = "advice_quality_gate",
    debug_token: Optional[str] = None,
) -> Dict[str, Any]:
    payload = {
        "case_id": seeded_item.get("case_id"),
        "seed_run_id": seed_run_id,
        "cleanup_tag": cleanup_tag,
        "spot_id": seeded_item.get("spot_id"),
        "config_id": seeded_item.get("config_id"),
        "solution_id": seeded_item.get("solution_id"),
        "cleanup_mode": cleanup_mode,
    }
    try:
        body = post_debug_json(f"{api_base_url.rstrip('/')}/debug/advice-fixture-cleanup", payload, debug_token)
        ok = body.get("status") in {"deleted", "archived", "noop", "not_found"}
        return {"ok": ok, **body}
    except Exception as exc:
        return {"ok": False, "case_id": seeded_item.get("case_id"), "solution_id": seeded_item.get("solution_id"), "error": str(exc)}


def post_debug_json(url: str, payload: Dict[str, Any], debug_token: Optional[str]) -> Dict[str, Any]:
    if not debug_token:
        return post_json(url, payload)
    return post_json(url, payload, headers={"X-Debug-Token": debug_token})


def fetch_advice_fixture_audit(api_base_url: str, seed_run_id: str, debug_token: Optional[str]) -> Dict[str, Any]:
    query = urlencode({"seed_run_id": seed_run_id, "limit": 100})
    summary_url = f"{api_base_url.rstrip('/')}/debug/advice-fixture-audit/summary?{query}"
    raw_url = f"{api_base_url.rstrip('/')}/debug/advice-fixture-audit?{query}"
    try:
        body = get_debug_json(summary_url, debug_token)
        events = compact_audit_events(body.get("events", []))
        summary = {
            "total_count": int(body.get("total_count", len(events))),
            "action_counts": body.get("action_counts", {}),
            "status_counts": body.get("status_counts", {}),
            "success_count": int(body.get("success_count", 0)),
            "failure_count": int(body.get("failure_count", 0)),
            "case_ids": body.get("case_ids", []),
            "seed_run_ids": body.get("seed_run_ids", []),
            "latest_event_at": body.get("latest_event_at"),
        }
        return {"enabled": True, "event_count": summary["total_count"], "events": events, "summary": summary, "warnings": []}
    except Exception as summary_exc:
        try:
            body = get_debug_json(raw_url, debug_token)
            events = compact_audit_events(body.get("events", []))
            summary = build_audit_summary_from_events(events)
            return {
                "enabled": True,
                "event_count": int(body.get("total_count", len(events))),
                "events": events,
                "summary": summary,
                "warnings": [f"Summary audit endpoint failed; used raw audit fallback: {summary_exc}"],
            }
        except Exception as raw_exc:
            return {"enabled": True, "event_count": 0, "events": [], "summary": {}, "warnings": [str(raw_exc)]}


def compact_audit_events(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {
            "event_id": event.get("event_id"),
            "action": event.get("action"),
            "case_id": event.get("case_id"),
            "result_status": event.get("result_status"),
            "success": event.get("success"),
            "solution_id": event.get("solution_id"),
        }
        for event in events
    ]


def build_audit_summary_from_events(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    action_counts: Dict[str, int] = {}
    status_counts: Dict[str, int] = {}
    case_ids = set()
    success_count = 0
    for event in events:
        action = event.get("action")
        result_status = event.get("result_status")
        if action:
            action_counts[action] = action_counts.get(action, 0) + 1
        if result_status:
            status_counts[result_status] = status_counts.get(result_status, 0) + 1
        if event.get("case_id"):
            case_ids.add(event["case_id"])
        if event.get("success"):
            success_count += 1
    return {
        "total_count": len(events),
        "action_counts": action_counts,
        "status_counts": status_counts,
        "success_count": success_count,
        "failure_count": len(events) - success_count,
        "case_ids": sorted(case_ids),
        "seed_run_ids": [],
        "latest_event_at": None,
    }


def get_debug_json(url: str, debug_token: Optional[str]) -> Dict[str, Any]:
    headers = {"X-Debug-Token": debug_token} if debug_token else None
    return get_json(url, headers=headers)


def post_json(url: str, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    req = request.Request(url, data=data, headers=request_headers, method="POST")
    with request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def get_json(url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    request_headers = {}
    if headers:
        request_headers.update(headers)
    req = request.Request(url, headers=request_headers, method="GET")
    with request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def parse_pytest_counts(output: str) -> Dict[str, int]:
    counts = {"passed": 0, "failed": 0, "skipped": 0}
    for key in counts:
        matches = re.findall(rf"(\d+)\s+{key}", output)
        if matches:
            counts[key] = int(matches[-1])
    return counts


def build_report(fixture_tests: Dict[str, Any], api_smoke: Optional[Dict[str, Any]], args: argparse.Namespace) -> Dict[str, Any]:
    return {
        "status": "UNKNOWN",
        "mode": "run",
        "options": build_options(args),
        "fixture_count": len(fixture_paths()),
        "api_case_count": 0 if api_smoke is None else int(api_smoke.get("total", 0)),
        "seed_run_id": None if api_smoke is None else api_smoke.get("seed_run_id"),
        "api_seed_enabled": False if api_smoke is None else bool(api_smoke.get("seed_enabled", False)),
        "api_seeded_count": 0 if api_smoke is None else int(api_smoke.get("seeded_count", 0)),
        "api_seeded_solution_ids": [] if api_smoke is None else list(api_smoke.get("seeded_solution_ids") or []),
        "api_seed_failures": [] if api_smoke is None else list(api_smoke.get("seed_failures") or []),
        "cleanup_enabled": False if api_smoke is None else bool(api_smoke.get("cleanup_enabled", False)),
        "cleanup_mode": args.cleanup_mode,
        "cleanup_tag": args.cleanup_tag,
        "debug_token_configured": bool(args.debug_token),
        "fetch_debug_audit": bool(args.fetch_debug_audit),
        "audit_lookup_enabled": False if api_smoke is None else bool(api_smoke.get("audit_lookup_enabled", False)),
        "audit_event_count": 0 if api_smoke is None else int(api_smoke.get("audit_event_count", 0)),
        "audit_summary": {} if api_smoke is None else dict(api_smoke.get("audit_summary") or {}),
        "audit_events_summary": [] if api_smoke is None else list(api_smoke.get("audit_events_summary") or []),
        "audit_warnings": [] if api_smoke is None else list(api_smoke.get("audit_warnings") or []),
        "cleanup_count": 0 if api_smoke is None else int(api_smoke.get("cleanup_count", 0)),
        "cleanup_failures": [] if api_smoke is None else list(api_smoke.get("cleanup_failures") or []),
        "api_skipped_setup_dependent_count": len(setup_dependent_case_ids()) if api_smoke is None else int(api_smoke.get("skipped_setup_dependent_count", 0)),
        "api_skipped_setup_dependent_case_ids": setup_dependent_case_ids() if api_smoke is None else list(api_smoke.get("skipped_setup_dependent_case_ids") or []),
        "fixture_tests": fixture_tests,
        "api_smoke": api_smoke,
        "generated_at": datetime.utcnow().isoformat(),
    }


def build_options(args: argparse.Namespace) -> Dict[str, Any]:
    return {
        "api_base_url": args.api_base_url,
        "skip_api": bool(args.skip_api),
        "require_fixtures": bool(args.require_fixtures),
        "seed_setup_fixtures": bool(args.seed_setup_fixtures),
        "cleanup_seeded_fixtures": bool(args.cleanup_seeded_fixtures),
        "cleanup_mode": args.cleanup_mode,
        "cleanup_tag": args.cleanup_tag,
        "debug_token_configured": bool(args.debug_token),
        "fetch_debug_audit": bool(args.fetch_debug_audit),
        "history_json": args.history_json,
        "append_history": bool(args.append_history),
        "history_limit": int(args.history_limit),
        "compare_history": bool(args.compare_history),
        "history_guard": bool(args.history_guard),
        "history_guard_mode": args.history_guard_mode,
        "max_fixture_failed_delta": int(args.max_fixture_failed_delta),
        "max_api_failed_delta": int(args.max_api_failed_delta),
        "max_fixture_skipped_delta": int(args.max_fixture_skipped_delta),
        "max_audit_failure_count": int(args.max_audit_failure_count),
        "max_cleanup_failure_count": int(args.max_cleanup_failure_count),
        "forbidden_audit_statuses": list(args.forbid_audit_status or []),
        "pytest_args": args.pytest_args,
    }


def build_dry_run_report(args: argparse.Namespace) -> Dict[str, Any]:
    api_cases = []
    skipped_setup = []
    for path in fixture_paths():
        data = load_fixture(path)
        if "setup_solution" in data:
            if args.seed_setup_fixtures and data.get("api_smoke") is not False:
                api_cases.append(data.get("case_id", path.stem))
            elif args.seed_setup_fixtures:
                api_cases.append(data.get("case_id", path.stem))
            else:
                skipped_setup.append(data.get("case_id", path.stem))
        elif data.get("api_smoke") is not False:
            api_cases.append(data.get("case_id", path.stem))
    return {
        "status": "DRY_RUN",
        "exit_code": 0,
        "mode": "dry_run",
        "options": build_options(args),
        "fixture_count": len(fixture_paths()),
        "seed_run_id": None,
        "api_case_count": 0 if args.skip_api else len(api_cases),
        "api_seed_enabled": bool(args.seed_setup_fixtures),
        "api_seeded_count": 0,
        "api_seeded_solution_ids": [],
        "api_seed_failures": [],
        "cleanup_enabled": bool(args.cleanup_seeded_fixtures),
        "cleanup_mode": args.cleanup_mode,
        "cleanup_tag": args.cleanup_tag,
        "debug_token_configured": bool(args.debug_token),
        "fetch_debug_audit": bool(args.fetch_debug_audit),
        "audit_lookup_enabled": bool(args.fetch_debug_audit),
        "audit_event_count": 0,
        "audit_summary": {},
        "audit_events_summary": [],
        "audit_warnings": [],
        "cleanup_count": 0,
        "cleanup_failures": [],
        "api_skipped_setup_dependent_count": len(skipped_setup),
        "api_skipped_setup_dependent_case_ids": skipped_setup,
        "planned": {
            "fixture_command": fixture_test_command(args.pytest_args),
            "api_cases": [] if args.skip_api else api_cases,
            "api_skipped_setup_dependent_cases": skipped_setup,
            "cleanup_seeded_fixtures": bool(args.cleanup_seeded_fixtures),
            "cleanup_mode": args.cleanup_mode,
            "cleanup_tag": args.cleanup_tag,
            "debug_token_configured": bool(args.debug_token),
            "fetch_debug_audit": bool(args.fetch_debug_audit),
            "history_json": args.history_json,
            "append_history": bool(args.append_history),
            "history_limit": int(args.history_limit),
            "compare_history": bool(args.compare_history),
            "history_guard": bool(args.history_guard),
            "history_guard_mode": args.history_guard_mode,
            "reports": {"json": args.report_json, "markdown": args.report_md},
        },
        "generated_at": datetime.utcnow().isoformat(),
    }


def calculate_status(report: Dict[str, Any]) -> Dict[str, Any]:
    if int((report.get("fixture_tests") or {}).get("exit_code", 1)) != 0:
        return {"status": "FAIL", "exit_code": 1}
    api_smoke = report.get("api_smoke")
    if api_smoke and int(api_smoke.get("exit_code", 1)) != 0:
        return {"status": "FAIL", "exit_code": 1}
    return {"status": "PASS", "exit_code": 0}


def attach_history_state(report: Dict[str, Any], args: argparse.Namespace, append: bool) -> None:
    history = load_history(args.history_json)
    entry = build_history_entry(report)
    if args.compare_history:
        report["history_comparison"] = compare_with_previous(history, entry)
    else:
        report["history_comparison"] = {"enabled": False, "has_previous": False}
    report["history"] = {
        "path": args.history_json,
        "append_enabled": bool(append),
        "compare_enabled": bool(args.compare_history),
        "history_limit": int(args.history_limit),
        "existing_run_count": len(history.get("runs", [])),
    }
    report["history"]["appended"] = False


def build_history_entry(report: Dict[str, Any]) -> Dict[str, Any]:
    fixture = report.get("fixture_tests") or {}
    api = report.get("api_smoke") or {}
    return {
        "generated_at": report.get("generated_at"),
        "status": report.get("status"),
        "exit_code": int(report.get("exit_code", 0)),
        "fixture_count": int(report.get("fixture_count", 0)),
        "api_case_count": int(report.get("api_case_count", 0)),
        "api_seed_enabled": bool(report.get("api_seed_enabled", False)),
        "api_seeded_count": int(report.get("api_seeded_count", 0)),
        "cleanup_enabled": bool(report.get("cleanup_enabled", False)),
        "cleanup_count": int(report.get("cleanup_count", 0)),
        "audit_lookup_enabled": bool(report.get("audit_lookup_enabled", False)),
        "audit_event_count": int(report.get("audit_event_count", 0)),
        "audit_summary": compact_audit_summary(report.get("audit_summary") or {}),
        "api_skipped_setup_dependent_count": int(report.get("api_skipped_setup_dependent_count", 0)),
        "fixture_tests": {
            "passed": int(fixture.get("passed", 0)),
            "failed": int(fixture.get("failed", 0)),
            "skipped": int(fixture.get("skipped", 0)),
        },
        "api_smoke": {
            "passed": int(api.get("passed", 0)) if api else 0,
            "failed": int(api.get("failed", 0)) if api else 0,
        },
        "history_guard": {
            "passed": bool((report.get("history_guard") or {}).get("passed", True)),
            "violation_count": len((report.get("history_guard") or {}).get("violations") or []),
            "violation_codes": [item.get("code") for item in (report.get("history_guard") or {}).get("violations") or []],
        },
    }


def compact_audit_summary(summary: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "action_counts": dict(summary.get("action_counts") or {}),
        "status_counts": dict(summary.get("status_counts") or {}),
        "success_count": int(summary.get("success_count", 0)),
        "failure_count": int(summary.get("failure_count", 0)),
        "case_ids": list(summary.get("case_ids") or []),
    }


def load_history(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {"version": 1, "runs": []}
    history_path = Path(path)
    if not history_path.exists():
        return {"version": 1, "runs": []}
    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"History JSON is invalid: {history_path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"History JSON must contain an object: {history_path}")
    runs = data.get("runs", [])
    if not isinstance(runs, list):
        raise ValueError(f"History JSON runs must be a list: {history_path}")
    return {"version": int(data.get("version", 1)), "runs": runs}


def append_history(path: str, entry: Dict[str, Any], limit: int) -> Dict[str, Any]:
    history = load_history(path)
    runs = list(history.get("runs", []))
    runs.append(entry)
    if limit > 0:
        runs = runs[-limit:]
    updated = {"version": 1, "runs": runs}
    history_path = Path(path)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return updated


def compare_with_previous(history: Dict[str, Any], current: Dict[str, Any]) -> Dict[str, Any]:
    runs = history.get("runs") or []
    if not runs:
        return {"enabled": True, "has_previous": False}
    previous = runs[-1]
    return {
        "enabled": True,
        "has_previous": True,
        "previous_generated_at": previous.get("generated_at"),
        "fixture_count_delta": delta(current, previous, "fixture_count"),
        "api_case_count_delta": delta(current, previous, "api_case_count"),
        "fixture_failed_delta": nested_delta(current, previous, "fixture_tests", "failed"),
        "fixture_skipped_delta": nested_delta(current, previous, "fixture_tests", "skipped"),
        "api_failed_delta": nested_delta(current, previous, "api_smoke", "failed"),
        "audit_event_count_delta": delta(current, previous, "audit_event_count"),
        "cleanup_count_delta": delta(current, previous, "cleanup_count"),
        "status_count_delta": count_delta(
            ((current.get("audit_summary") or {}).get("status_counts") or {}),
            ((previous.get("audit_summary") or {}).get("status_counts") or {}),
        ),
    }


def delta(current: Dict[str, Any], previous: Dict[str, Any], key: str) -> int:
    return int(current.get(key, 0)) - int(previous.get(key, 0))


def nested_delta(current: Dict[str, Any], previous: Dict[str, Any], parent: str, key: str) -> int:
    return int((current.get(parent) or {}).get(key, 0)) - int((previous.get(parent) or {}).get(key, 0))


def count_delta(current: Dict[str, Any], previous: Dict[str, Any]) -> Dict[str, int]:
    keys = sorted(set(current) | set(previous))
    return {key: int(current.get(key, 0)) - int(previous.get(key, 0)) for key in keys if int(current.get(key, 0)) - int(previous.get(key, 0)) != 0}


def build_history_guard_policy(args: argparse.Namespace) -> Dict[str, Any]:
    return {
        "enabled": bool(args.history_guard),
        "mode": args.history_guard_mode,
        "max_fixture_failed_delta": int(args.max_fixture_failed_delta),
        "max_api_failed_delta": int(args.max_api_failed_delta),
        "max_fixture_skipped_delta": int(args.max_fixture_skipped_delta),
        "max_audit_failure_count": int(args.max_audit_failure_count),
        "max_cleanup_failure_count": int(args.max_cleanup_failure_count),
        "forbidden_audit_statuses": list(args.forbid_audit_status or []),
    }


def apply_history_guard(report: Dict[str, Any], args: argparse.Namespace) -> None:
    guard = evaluate_history_guard(report, build_history_guard_policy(args))
    report["history_guard"] = guard
    if guard.get("enabled") and guard.get("mode") == "fail" and not guard.get("passed", True):
        report["status"] = "FAIL"
        report["exit_code"] = 1


def evaluate_history_guard(report: Dict[str, Any], policy: Dict[str, Any]) -> Dict[str, Any]:
    if not policy.get("enabled"):
        return {"enabled": False, "mode": policy.get("mode", "warn"), "passed": True, "violations": [], "policy": policy}
    violations = []
    comparison = report.get("history_comparison") or {}
    if comparison.get("has_previous"):
        _add_delta_violation(violations, "fixture_failed_delta", comparison.get("fixture_failed_delta", 0), policy["max_fixture_failed_delta"])
        _add_delta_violation(violations, "api_failed_delta", comparison.get("api_failed_delta", 0), policy["max_api_failed_delta"])
        _add_delta_violation(violations, "fixture_skipped_delta", comparison.get("fixture_skipped_delta", 0), policy["max_fixture_skipped_delta"])
    elif policy.get("enabled"):
        violations.append({
            "code": "history_missing",
            "message": "History guard has no previous run for delta checks.",
            "actual": None,
            "limit": None,
            "severity": "info",
        })
    audit_summary = report.get("audit_summary") or {}
    _add_absolute_violation(violations, "audit_failure_count", audit_summary.get("failure_count", 0), policy["max_audit_failure_count"])
    _add_absolute_violation(violations, "cleanup_failure_count", len(report.get("cleanup_failures") or []), policy["max_cleanup_failure_count"])
    status_counts = audit_summary.get("status_counts") or {}
    for status in policy.get("forbidden_audit_statuses") or []:
        count = int(status_counts.get(status, 0))
        if count > 0:
            violations.append({
                "code": "forbidden_audit_status",
                "message": f"Forbidden audit status '{status}' appeared {count} time(s).",
                "actual": count,
                "limit": 0,
                "status": status,
            })
    blocking = [item for item in violations if item.get("severity") != "info"]
    return {
        "enabled": True,
        "mode": policy.get("mode", "warn"),
        "passed": not blocking,
        "violations": violations,
        "policy": policy,
    }


def _add_delta_violation(violations: List[Dict[str, Any]], code: str, actual: Any, limit: int) -> None:
    actual_int = int(actual or 0)
    if actual_int > limit:
        violations.append({
            "code": code,
            "message": f"{code} {format_signed(actual_int)} exceeds {format_signed(limit)}.",
            "actual": actual_int,
            "limit": limit,
        })


def _add_absolute_violation(violations: List[Dict[str, Any]], code: str, actual: Any, limit: int) -> None:
    actual_int = int(actual or 0)
    if actual_int > limit:
        violations.append({
            "code": code,
            "message": f"{code} {actual_int} exceeds {limit}.",
            "actual": actual_int,
            "limit": limit,
        })


def write_reports(report: Dict[str, Any], json_path: Optional[str], md_path: Optional[str]) -> None:
    if json_path:
        path = Path(json_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if md_path:
        path = Path(md_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_markdown(report), encoding="utf-8")


def render_markdown(report: Dict[str, Any]) -> str:
    fixture = report.get("fixture_tests") or {}
    api = report.get("api_smoke") or {}
    planned = report.get("planned") or {}
    lines = [
        "# Advice Quality Gate Report",
        "",
        f"Status: {report.get('status', 'UNKNOWN')}",
        f"Generated at: {report.get('generated_at', '-')}",
        f"Mode: {report.get('mode', 'run')}",
        f"Fixture count: {report.get('fixture_count', 0)}",
        f"Seed run id: {report.get('seed_run_id') or '-'}",
        f"API seed enabled: {report.get('api_seed_enabled', False)}",
        f"API seeded count: {report.get('api_seeded_count', 0)}",
        f"Cleanup enabled: {report.get('cleanup_enabled', False)}",
        f"Cleanup mode: {report.get('cleanup_mode', '-')}",
        f"Cleanup tag: {report.get('cleanup_tag', '-')}",
        f"Debug token configured: {report.get('debug_token_configured', False)}",
        f"Audit lookup enabled: {report.get('audit_lookup_enabled', False)}",
        f"Audit event count: {report.get('audit_event_count', 0)}",
        f"Cleanup count: {report.get('cleanup_count', 0)}",
        f"API setup-dependent skipped: {report.get('api_skipped_setup_dependent_count', 0)}",
        "",
        "## Fixture Tests",
        "",
        f"Exit code: {fixture.get('exit_code', '-')}",
        f"Passed: {fixture.get('passed', 0)}",
        f"Failed: {fixture.get('failed', 0)}",
        f"Skipped: {fixture.get('skipped', 0)}",
        "",
        "```text",
        str(fixture.get("stdout_tail") or ""),
        "```",
        "",
        "## API Smoke",
        "",
        f"Total: {api.get('total', 'skipped')}",
        f"Passed: {api.get('passed', '-')}",
        f"Failed: {api.get('failed', '-')}",
        f"Seed enabled: {api.get('seed_enabled', report.get('api_seed_enabled', False))}",
        f"Seeded: {api.get('seeded_count', report.get('api_seeded_count', 0))}",
        f"Cleanup enabled: {api.get('cleanup_enabled', report.get('cleanup_enabled', False))}",
        f"Cleanup mode: {api.get('cleanup_mode', report.get('cleanup_mode', '-'))}",
        f"Cleanup tag: {api.get('cleanup_tag', report.get('cleanup_tag', '-'))}",
        f"Debug token configured: {api.get('debug_token_configured', report.get('debug_token_configured', False))}",
        f"Audit lookup enabled: {api.get('audit_lookup_enabled', report.get('audit_lookup_enabled', False))}",
        f"Audit event count: {api.get('audit_event_count', report.get('audit_event_count', 0))}",
        f"Cleanup count: {api.get('cleanup_count', report.get('cleanup_count', 0))}",
        f"Setup-dependent skipped: {api.get('skipped_setup_dependent_count', report.get('api_skipped_setup_dependent_count', 0))}",
        "",
        "| Case | OK | Status | Source | Error |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in api.get("items") or []:
        lines.append(f"| {item.get('case_id')} | {item.get('ok')} | {item.get('status', '-')} | {item.get('source', '-')} | {item.get('error', '-')} |")
    if not api.get("items"):
        lines.append("| None | - | - | - | - |")
    skipped_setup = report.get("api_skipped_setup_dependent_case_ids") or api.get("skipped_setup_dependent_case_ids") or []
    seed_failures = report.get("api_seed_failures") or api.get("seed_failures") or []
    cleanup_failures = report.get("cleanup_failures") or api.get("cleanup_failures") or []
    audit_warnings = report.get("audit_warnings") or api.get("audit_warnings") or []
    audit_events = report.get("audit_events_summary") or api.get("audit_events_summary") or []
    audit_summary = report.get("audit_summary") or api.get("audit_summary") or {}
    lines.extend([
        "",
        "### Setup-Dependent Cases",
        "",
        ", ".join(skipped_setup) if skipped_setup else "None",
        "",
        "### Seed Failures",
        "",
        ", ".join(f"{item.get('case_id')}: {item.get('error')}" for item in seed_failures) if seed_failures else "None",
        "",
        "### Cleanup Failures",
        "",
        ", ".join(f"{item.get('case_id')}: {item.get('error') or item.get('warnings')}" for item in cleanup_failures) if cleanup_failures else "None",
        "",
        "### Audit Summary",
        "",
        f"Total: {audit_summary.get('total_count', report.get('audit_event_count', 0))}",
        f"Success: {audit_summary.get('success_count', 0)}",
        f"Failure: {audit_summary.get('failure_count', 0)}",
        f"Actions: {format_counts(audit_summary.get('action_counts', {}))}",
        f"Statuses: {format_counts(audit_summary.get('status_counts', {}))}",
        f"Cases: {', '.join(audit_summary.get('case_ids') or []) or 'None'}",
        "",
        "### Audit Events",
        "",
        ", ".join(f"{item.get('case_id')}:{item.get('action')}:{item.get('result_status')}" for item in audit_events) if audit_events else "None",
        "",
        "### Audit Warnings",
        "",
        ", ".join(str(item) for item in audit_warnings) if audit_warnings else "None",
    ])
    if planned:
        lines.extend([
            "",
            "## Dry Run Plan",
            "",
            f"Fixture command: `{' '.join(planned.get('fixture_command') or [])}`",
            f"API cases: {', '.join(planned.get('api_cases') or []) or 'skipped'}",
            f"Seed setup fixtures: {report.get('api_seed_enabled', False)}",
            f"Cleanup seeded fixtures: {planned.get('cleanup_seeded_fixtures', False)}",
            f"Cleanup mode: {planned.get('cleanup_mode', '-')}",
            f"Debug token configured: {planned.get('debug_token_configured', False)}",
            f"Fetch debug audit: {planned.get('fetch_debug_audit', False)}",
            f"API setup-dependent skipped: {', '.join(planned.get('api_skipped_setup_dependent_cases') or []) or 'none'}",
        ])
    comparison = report.get("history_comparison") or {}
    lines.extend(["", "## History Comparison", ""])
    if not comparison.get("enabled"):
        lines.append("History comparison disabled.")
    elif not comparison.get("has_previous"):
        lines.append("No previous history entry.")
    else:
        lines.extend([
            f"Previous: {comparison.get('previous_generated_at', '-')}",
            f"Fixture delta: {format_signed(comparison.get('fixture_count_delta', 0))}",
            f"API case delta: {format_signed(comparison.get('api_case_count_delta', 0))}",
            f"Fixture failed delta: {format_signed(comparison.get('fixture_failed_delta', 0))}",
            f"Fixture skipped delta: {format_signed(comparison.get('fixture_skipped_delta', 0))}",
            f"API failed delta: {format_signed(comparison.get('api_failed_delta', 0))}",
            f"Audit event delta: {format_signed(comparison.get('audit_event_count_delta', 0))}",
            f"Cleanup delta: {format_signed(comparison.get('cleanup_count_delta', 0))}",
            f"Status deltas: {format_signed_counts(comparison.get('status_count_delta', {}))}",
        ])
    guard = report.get("history_guard") or {}
    lines.extend(["", "## History Guard", ""])
    if not guard.get("enabled"):
        lines.append("History guard disabled.")
    else:
        lines.extend([
            f"Mode: {guard.get('mode', 'warn')}",
            f"Passed: {guard.get('passed', True)}",
            "Violations:",
        ])
        violations = guard.get("violations") or []
        if violations:
            for item in violations:
                lines.append(f"- {item.get('code')}: {item.get('message')}")
        else:
            lines.append("- None")
    lines.extend(["", "## Recommendation", "", recommendation_for(report)])
    return "\n".join(lines) + "\n"


def format_counts(counts: Dict[str, Any]) -> str:
    return ", ".join(f"{key}={value}" for key, value in sorted(counts.items())) if counts else "None"


def format_signed(value: Any) -> str:
    number = int(value or 0)
    return f"+{number}" if number > 0 else str(number)


def format_signed_counts(counts: Dict[str, Any]) -> str:
    return ", ".join(f"{key}={format_signed(value)}" for key, value in sorted(counts.items())) if counts else "None"


def recommendation_for(report: Dict[str, Any]) -> str:
    if report.get("status") == "DRY_RUN":
        return "Dry run only; execute quick/api/strict mode to validate advice behavior."
    if report.get("status") == "PASS":
        return "Advice endpoint contract is healthy for the current fixture set."
    return "Inspect failed fixture or API smoke cases before changing advisor behavior."


def render_summary(report: Dict[str, Any]) -> str:
    if report.get("status") == "DRY_RUN":
        planned = report.get("planned") or {}
        return f"Advice quality gate DRY_RUN: fixtures={report.get('fixture_count', 0)}, api_cases={len(planned.get('api_cases') or [])}"
    fixture = report.get("fixture_tests") or {}
    api = report.get("api_smoke") or {}
    return f"Advice quality gate {report.get('status')}: fixtures exit={fixture.get('exit_code')}, api_failed={api.get('failed', 'skipped')}"


if __name__ == "__main__":
    raise SystemExit(main())
