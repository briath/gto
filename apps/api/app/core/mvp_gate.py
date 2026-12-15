from __future__ import annotations

from typing import Any, Dict, List

from app.core.mvp_scope import MVP_SCOPE_ID


MIN_READY_COVERAGE_PERCENT = 70.0
MIN_WARNING_COVERAGE_PERCENT = 30.0
MIN_READY_EXACT_PERCENT = 50.0
MIN_WARNING_EXACT_PERCENT = 10.0


def build_mvp_gate(
    *,
    readiness: Any,
    coverage: Dict[str, Any],
    inventory: Any,
    batch_backlog: Dict[str, Any],
) -> Dict[str, Any]:
    checks = [
        _coverage_exists_check(coverage),
        _coverage_percent_check(coverage),
        _exact_ready_exists_check(coverage),
        _exact_ready_percent_check(coverage),
        _primary_build_check(inventory),
        _real_solver_source_check(inventory),
        _batch_backlog_check(batch_backlog),
        _source_safety_check(readiness),
        _scope_clarity_check(),
    ]
    blocking_reasons = [check["message"] for check in checks if check["status"] == "fail"]
    warnings = [check["message"] for check in checks if check["status"] == "warning"]
    score = max(0, min(100, 100 + sum(int(check["score_delta"]) for check in checks)))
    status = "blocked" if blocking_reasons else "warning" if warnings else "ready"
    coverage_percent = float(coverage.get("coverage_percent", 0.0))
    exact_ready_percent = float(coverage.get("exact_ready_percent", 0.0))
    return {
        "scope_id": MVP_SCOPE_ID,
        "status": status,
        "score": score,
        "can_use_for_study": coverage_percent > 0 and not blocking_reasons,
        "can_label_as_gto_like_mvp": status == "ready",
        "coverage_percent": coverage_percent,
        "exact_ready_percent": exact_ready_percent,
        "checks": checks,
        "blocking_reasons": blocking_reasons,
        "warnings": warnings,
        "next_actions": _next_actions(status, checks, batch_backlog, coverage),
        "batch_backlog": batch_backlog,
    }


def _coverage_exists_check(coverage: Dict[str, Any]) -> Dict[str, Any]:
    covered = int(coverage.get("covered_cells", 0))
    return _check(
        "coverage_exists",
        "pass" if covered > 0 else "fail",
        0 if covered > 0 else -25,
        "MVP coverage has at least one covered cell." if covered > 0 else "No MVP coverage cells are covered yet.",
        actual=covered,
        expected="> 0 covered cells",
    )


def _coverage_percent_check(coverage: Dict[str, Any]) -> Dict[str, Any]:
    value = float(coverage.get("coverage_percent", 0.0))
    if value >= MIN_READY_COVERAGE_PERCENT:
        status, delta, message = "pass", 0, "Coverage is high enough for MVP readiness."
    elif value >= MIN_WARNING_COVERAGE_PERCENT:
        status, delta, message = "warning", -8, "Coverage is usable for study but below the ready threshold."
    elif value > 0:
        status, delta, message = "warning", -15, "Coverage exists but is still very thin."
    else:
        status, delta, message = "fail", -20, "Coverage is 0%; fill MVP missing cells first."
    return _check("coverage_percent", status, delta, message, actual=value, expected=f">= {MIN_READY_COVERAGE_PERCENT}% ready")


def _exact_ready_exists_check(coverage: Dict[str, Any]) -> Dict[str, Any]:
    exact = int(coverage.get("exact_ready_cells", 0))
    return _check(
        "exact_ready_exists",
        "pass" if exact > 0 else "fail",
        0 if exact > 0 else -30,
        "At least one MVP cell has exact-ready solver data." if exact > 0 else "No MVP cells have exact-ready solver data.",
        actual=exact,
        expected="> 0 exact-ready cells",
    )


def _exact_ready_percent_check(coverage: Dict[str, Any]) -> Dict[str, Any]:
    value = float(coverage.get("exact_ready_percent", 0.0))
    if value >= MIN_READY_EXACT_PERCENT:
        status, delta, message = "pass", 0, "Exact-ready coverage is high enough for MVP labeling."
    elif value >= MIN_WARNING_EXACT_PERCENT:
        status, delta, message = "warning", -10, "Exact-ready coverage exists but is below the ready threshold."
    elif value > 0:
        status, delta, message = "warning", -18, "Exact-ready coverage is present but too small for MVP labeling."
    else:
        status, delta, message = "fail", -25, "Exact-ready coverage is 0%; run and validate real solver output."
    return _check("exact_ready_percent", status, delta, message, actual=value, expected=f">= {MIN_READY_EXACT_PERCENT}% ready")


def _primary_build_check(inventory: Any) -> Dict[str, Any]:
    primary = getattr(inventory, "primary_build_id", None)
    return _check(
        "primary_build",
        "pass" if primary else "warning",
        0 if primary else -5,
        f"Primary knowledge-base build is selected: {primary}." if primary else "No explicit primary knowledge-base build is selected.",
        actual=primary,
        expected="primary_build_id is set",
    )


def _real_solver_source_check(inventory: Any) -> Dict[str, Any]:
    counts = getattr(inventory, "solution_counts", {}) or {}
    total = int(counts.get("total", 0))
    real = int(counts.get("real", 0))
    demo = int(counts.get("demo", 0))
    if real > 0:
        status, delta, message = "pass", 0, "Real-solver solution records are present."
    elif total > 0 and demo > 0:
        status, delta, message = "fail", -25, "Solution database is fake/demo-only; do not label it as GTO-like."
    else:
        status, delta, message = "warning", -8, "No real-solver solution records are present yet."
    return _check("real_solver_source", status, delta, message, actual={"total": total, "real": real, "demo": demo}, expected="real > 0")


def _batch_backlog_check(backlog: Dict[str, Any]) -> Dict[str, Any]:
    queued = int(backlog.get("queued_count", 0))
    running = int(backlog.get("running_count", 0))
    failed = int(backlog.get("failed_count", 0))
    if failed > 0:
        return _check("batch_backlog", "fail", -20, "MVP batches have failed items that need inspection.", actual=backlog, expected="failed_count = 0")
    if queued > 0 or running > 0:
        return _check("batch_backlog", "warning", -6, "MVP batches still have queued or running work.", actual=backlog, expected="queued/running = 0")
    return _check("batch_backlog", "pass", 0, "No queued/running/failed MVP batch backlog.", actual=backlog, expected="no active backlog")


def _source_safety_check(readiness: Any) -> Dict[str, Any]:
    rules = getattr(readiness, "quality_rules", {}) or {}
    safe = rules.get("mock_fallback_is_exact") is False and rules.get("similar_library_is_exact") is False
    return _check(
        "source_safety",
        "pass" if safe else "fail",
        0 if safe else -30,
        "Mock and similar-library answers are not treated as exact." if safe else "Source safety rules allow non-exact answers as exact.",
        actual=rules,
        expected="mock/similar exact flags are false",
    )


def _scope_clarity_check() -> Dict[str, Any]:
    return _check(
        "scope_clarity",
        "pass",
        0,
        "MVP scope is explicit and machine-checkable.",
        actual=MVP_SCOPE_ID,
        expected=MVP_SCOPE_ID,
    )


def _next_actions(status: str, checks: List[Dict[str, Any]], backlog: Dict[str, Any], coverage: Dict[str, Any]) -> List[str]:
    actions: List[str] = []
    failed = {check["name"] for check in checks if check["status"] == "fail"}
    warned = {check["name"] for check in checks if check["status"] == "warning"}
    if "coverage_exists" in failed or "coverage_percent" in failed or "coverage_percent" in warned:
        actions.append("Generate missing MVP coverage and create a missing batch.")
    if "exact_ready_exists" in failed or "exact_ready_percent" in failed or "exact_ready_percent" in warned:
        actions.append("Run MVP solve chunks until validated EV-backed solutions appear.")
    if int(backlog.get("queued_count", 0)) > 0:
        actions.append("Continue MVP batch chunks for queued items.")
    if int(backlog.get("failed_count", 0)) > 0:
        actions.append("Inspect failed MVP batch items before more solving.")
    if "primary_build" in warned:
        actions.append("Select or activate a primary knowledge-base build when coverage is validated.")
    if "real_solver_source" in failed or "real_solver_source" in warned:
        actions.append("Use real solver configs for MVP solution records.")
    if not actions and status == "ready":
        actions.append("Use /decision/advice for in-scope situations and trust source=library exact answers.")
    if not actions:
        actions.append("Review /mvp/coverage and /mvp/readiness for the next bottleneck.")
    missing = coverage.get("top_missing_cells") or []
    if missing:
        top = missing[0]
        actions.append(
            f"Prioritize missing cell {top.get('stack_bucket')} {top.get('board_texture')} {top.get('hero_bucket')}."
        )
    return actions


def _check(name: str, status: str, score_delta: int, message: str, *, actual: Any, expected: Any) -> Dict[str, Any]:
    return {
        "name": name,
        "status": status,
        "score_delta": score_delta,
        "message": message,
        "actual": actual,
        "expected": expected,
    }
