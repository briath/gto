from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib import request


DEFAULT_FIXTURE_TEST = "apps/api/tests/test_capture_regression_fixtures.py"
DEFAULT_FIXTURE_DIR = Path("apps/api/tests/fixtures/capture_regression")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run capture regression quality gate.")
    parser.add_argument("--api-base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--skip-api", action="store_true")
    parser.add_argument("--allow-warning", action="store_true")
    parser.add_argument("--report-json")
    parser.add_argument("--report-md")
    parser.add_argument("--pytest-args", default="")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be checked without running pytest or API calls.")
    parser.add_argument("--require-fixtures", action="store_true", help="Fail when no exported capture regression fixtures exist.")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        if args.dry_run:
            report = build_dry_run_report(args)
            write_reports(report, args.report_json, args.report_md)
            print(render_summary(report))
            return 0
        fixture = run_fixture_tests(args.pytest_args, require_fixtures=args.require_fixtures)
        api = None if args.skip_api else fetch_api_quality(args.api_base_url)
        report = build_report(fixture, api, args)
        status = calculate_status(report, allow_warning=args.allow_warning)
        report["status"] = status["status"]
        report["exit_code"] = status["exit_code"]
        write_reports(report, args.report_json, args.report_md)
        print(render_summary(report))
        return int(status["exit_code"])
    except Exception as exc:
        report = {"status": "ERROR", "exit_code": 2, "generated_at": datetime.utcnow().isoformat(), "error": str(exc)}
        write_reports(report, args.report_json, args.report_md)
        print(f"Capture quality gate error: {exc}", file=sys.stderr)
        return 2


def fixture_files_exist() -> bool:
    return DEFAULT_FIXTURE_DIR.exists() and any(DEFAULT_FIXTURE_DIR.glob("*.json"))


def fixture_test_command(pytest_args: str = "") -> List[str]:
    command = [sys.executable, "-m", "pytest", DEFAULT_FIXTURE_TEST, "-q"]
    if pytest_args:
        command.extend(pytest_args.split())
    return command


def run_fixture_tests(pytest_args: str = "", require_fixtures: bool = False) -> Dict[str, Any]:
    if not fixture_files_exist():
        if require_fixtures:
            return {
                "exit_code": 1,
                "stdout_tail": "No exported capture regression fixtures and --require-fixtures was set.",
                "passed": 0,
                "failed": 1,
                "skipped": 0,
            }
        return {
            "exit_code": 0,
            "stdout_tail": "No exported capture regression fixtures; skipped fixture pytest.",
            "passed": 0,
            "failed": 0,
            "skipped": 1,
        }
    command = fixture_test_command(pytest_args)
    completed = subprocess.run(command, capture_output=True, text=True)
    output = "\n".join(part for part in [completed.stdout, completed.stderr] if part)
    return {
        "exit_code": completed.returncode,
        "stdout_tail": "\n".join(output.splitlines()[-40:]),
        **parse_pytest_counts(output),
    }


def parse_pytest_counts(output: str) -> Dict[str, int]:
    counts = {"passed": 0, "failed": 0, "skipped": 0}
    for key in counts:
        matches = re.findall(rf"(\d+)\s+{key}", output)
        if matches:
            counts[key] = int(matches[-1])
    return counts


def fetch_api_quality(api_base_url: str) -> Dict[str, Any]:
    base = api_base_url.rstrip("/")
    return {
        "inventory": fetch_json(f"{base}/capture/regression-inventory"),
        "quality_gate": fetch_json(f"{base}/capture/regression-quality-gate"),
        "failures": fetch_json(f"{base}/capture/regression-failures"),
    }


def fetch_json(url: str) -> Dict[str, Any]:
    with request.urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def build_report(
    fixture_tests: Dict[str, Any],
    api_quality: Optional[Dict[str, Any]],
    args: Optional[argparse.Namespace] = None,
) -> Dict[str, Any]:
    api_gate = (api_quality or {}).get("quality_gate") if api_quality else None
    return {
        "status": "UNKNOWN",
        "mode": "run",
        "options": build_options(args),
        "fixture_tests": fixture_tests,
        "api_gate": api_gate,
        "inventory": (api_quality or {}).get("inventory") if api_quality else None,
        "failures": (api_quality or {}).get("failures") if api_quality else None,
        "generated_at": datetime.utcnow().isoformat(),
    }


def build_options(args: Optional[argparse.Namespace]) -> Dict[str, Any]:
    if not args:
        return {}
    return {
        "api_base_url": args.api_base_url,
        "skip_api": bool(args.skip_api),
        "allow_warning": bool(args.allow_warning),
        "require_fixtures": bool(args.require_fixtures),
        "pytest_args": args.pytest_args,
    }


def build_dry_run_report(args: argparse.Namespace) -> Dict[str, Any]:
    api_calls = [] if args.skip_api else [
        f"{args.api_base_url.rstrip('/')}/capture/regression-inventory",
        f"{args.api_base_url.rstrip('/')}/capture/regression-quality-gate",
        f"{args.api_base_url.rstrip('/')}/capture/regression-failures",
    ]
    return {
        "status": "DRY_RUN",
        "exit_code": 0,
        "mode": "dry_run",
        "options": build_options(args),
        "planned": {
            "fixture_command": fixture_test_command(args.pytest_args),
            "api_calls": api_calls,
            "reports": {"json": args.report_json, "markdown": args.report_md},
            "fixtures_present": fixture_files_exist(),
        },
        "fixture_tests": {
            "exit_code": None,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "stdout_tail": "Dry run only; fixture pytest was not executed.",
        },
        "api_gate": None,
        "inventory": None,
        "failures": None,
        "generated_at": datetime.utcnow().isoformat(),
    }


def calculate_status(report: Dict[str, Any], allow_warning: bool = False) -> Dict[str, Any]:
    fixture_exit = int((report.get("fixture_tests") or {}).get("exit_code", 1))
    if fixture_exit != 0:
        return {"status": "FAIL", "exit_code": 1}
    api_gate = report.get("api_gate")
    if not api_gate:
        return {"status": "PASS", "exit_code": 0}
    gate_status = str(api_gate.get("status") or "fail").lower()
    if gate_status == "pass":
        return {"status": "PASS", "exit_code": 0}
    if gate_status == "warning":
        return {"status": "WARNING", "exit_code": 0 if allow_warning else 1}
    return {"status": "FAIL", "exit_code": 1}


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
    gate = report.get("api_gate") or {}
    options = report.get("options") or {}
    planned = report.get("planned") or {}
    failures = ((report.get("failures") or {}).get("items") or []) if report.get("failures") else []
    lines = [
        "# Capture Quality Gate Report",
        "",
        f"Status: {report.get('status', 'UNKNOWN')}",
        f"Generated at: {report.get('generated_at', '-')}",
        f"Mode: {report.get('mode', 'run')}",
        f"Skip API: {options.get('skip_api', '-')}",
        f"Allow warning: {options.get('allow_warning', '-')}",
        f"Require fixtures: {options.get('require_fixtures', '-')}",
        "",
        "## Fixture Tests",
        "",
        f"Exit code: {fixture.get('exit_code')}",
        f"Passed: {fixture.get('passed', 0)}",
        f"Failed: {fixture.get('failed', 0)}",
        f"Skipped: {fixture.get('skipped', 0)}",
        "",
        "```text",
        str(fixture.get("stdout_tail") or ""),
        "```",
        "",
        "## API Gate",
        "",
        f"Status: {gate.get('status', 'skipped')}",
        f"Score: {gate.get('score', '-')}",
        f"Recommendation: {gate.get('recommendation', '-')}",
        "",
        "### Checks",
        "",
        "| Check | Status | Expected | Actual | Message |",
        "| --- | --- | --- | --- | --- |",
    ]
    checks = gate.get("checks") or []
    if checks:
        for check in checks:
            lines.append(
                "| {name} | {status} | {expected} | {actual} | {message} |".format(
                    name=check.get("name", "-"),
                    status=check.get("status", "-"),
                    expected=check.get("expected", "-"),
                    actual=check.get("actual", "-"),
                    message=check.get("message", "-"),
                )
            )
    else:
        lines.append("| None | skipped | - | - | - |")
    if planned:
        lines.extend([
            "",
            "## Dry Run Plan",
            "",
            f"Fixture command: `{' '.join(planned.get('fixture_command') or [])}`",
            f"Fixtures present: {planned.get('fixtures_present')}",
            f"API calls: {', '.join(planned.get('api_calls') or []) or 'skipped'}",
        ])
    lines.extend([
        "",
        "## Failures",
        "",
        "| Case | Type | Failures | Suggested fix |",
        "| --- | --- | --- | --- |",
    ])
    if failures:
        for item in failures:
            lines.append(
                "| {case_id} | {kind} | {failures} | {fix} |".format(
                    case_id=item.get("case_id", "-"),
                    kind=item.get("case_type") or item.get("type") or "-",
                    failures=", ".join(item.get("failures") or []),
                    fix=item.get("suggested_fix") or item.get("recommendation") or "-",
                )
            )
    else:
        lines.append("| None | - | - | - |")
    lines.extend(["", "## Recommendation", "", gate.get("recommendation") or "Fixture gate completed."])
    return "\n".join(lines) + "\n"


def render_summary(report: Dict[str, Any]) -> str:
    if report.get("status") == "DRY_RUN":
        planned = report.get("planned") or {}
        api_state = "skipped" if not planned.get("api_calls") else f"{len(planned.get('api_calls') or [])} planned"
        return f"Capture quality gate DRY_RUN: fixtures command planned, api={api_state}"
    fixture = report.get("fixture_tests") or {}
    gate = report.get("api_gate") or {}
    return f"Capture quality gate {report.get('status')}: fixtures exit={fixture.get('exit_code')}, api={gate.get('status', 'skipped')}"


if __name__ == "__main__":
    raise SystemExit(main())
