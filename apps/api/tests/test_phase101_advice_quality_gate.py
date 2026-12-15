import json

from scripts import ci_advice_history, export_advice_fixture, run_advice_quality_gate


def test_advice_gate_dry_run_writes_report(monkeypatch, tmp_path):
    fixture = tmp_path / "case.json"
    fixture.write_text(json.dumps({"case_id": "case", "request": {}, "expected": {}}), encoding="utf-8")
    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    report_path = tmp_path / "report.json"

    code = run_advice_quality_gate.main(["--dry-run", "--skip-api", "--report-json", str(report_path)])

    assert code == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["status"] == "DRY_RUN"
    assert report["fixture_count"] == 1


def test_ci_advice_history_prepare_skips_without_gh(monkeypatch, tmp_path):
    monkeypatch.setattr(ci_advice_history.shutil, "which", lambda name: None)

    result = ci_advice_history.prepare_history("Advice Quality Gate", "advice-quality-history", str(tmp_path / "history.json"))

    assert result["status"] == "skipped"


def test_ci_advice_history_list_candidate_runs_excludes_current(monkeypatch):
    class Completed:
        returncode = 0
        stdout = json.dumps([
            {"databaseId": 123, "number": 3},
            {"databaseId": 122, "number": 2},
        ])
        stderr = ""

    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    monkeypatch.setattr(ci_advice_history.subprocess, "run", lambda *args, **kwargs: Completed())

    runs = ci_advice_history.list_candidate_runs("Advice Quality Gate", 20)

    assert [run["databaseId"] for run in runs] == [122]


def test_ci_advice_history_summarize_history(tmp_path):
    history = tmp_path / "history.json"
    history.write_text(json.dumps({
        "version": 1,
        "runs": [
            {"generated_at": "first", "status": "PASS"},
            {"generated_at": "second", "status": "FAIL"},
        ],
    }), encoding="utf-8")

    summary = ci_advice_history.summarize_history(str(history))

    assert summary["exists"] is True
    assert summary["valid"] is True
    assert summary["run_count"] == 2
    assert summary["latest_status"] == "FAIL"


def test_advice_gate_require_fixtures_fails_when_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)

    result = run_advice_quality_gate.run_fixture_tests(require_fixtures=True)

    assert result["exit_code"] == 1
    assert result["failed"] == 1


def test_advice_gate_status_fails_on_api_failure():
    report = {
        "fixture_tests": {"exit_code": 0},
        "api_smoke": {"exit_code": 1, "failed": 1},
    }

    assert run_advice_quality_gate.calculate_status(report)["exit_code"] == 1


def test_export_advice_fixture_creates_expected_shape(tmp_path):
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps({"situation": {"hero_cards": ["Ah", "Kh"]}}), encoding="utf-8")

    code = export_advice_fixture.main([
        "--case-id",
        "sample_case",
        "--description",
        "sample",
        "--request-json",
        str(request_path),
        "--expected-status",
        "fallback",
        "--expected-source",
        "mock_fallback",
        "--requires-best-action",
        "true",
        "--allowed-warning",
        "fallback",
        "--out-dir",
        str(tmp_path),
    ])

    assert code == 0
    fixture = json.loads((tmp_path / "sample_case.json").read_text(encoding="utf-8"))
    assert fixture["case_id"] == "sample_case"
    assert fixture["expected"]["requires_best_action"] is True
    assert fixture["expected"]["forbid_exact_gto_mask"] is True


def test_advice_gate_reports_setup_dependent_api_skips(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({"case_id": "setup_case", "setup_solution": {}, "request": {}, "expected": {}}), encoding="utf-8")
    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)

    api = run_advice_quality_gate.run_api_smoke("http://127.0.0.1:1")
    report = run_advice_quality_gate.build_report({"exit_code": 0}, api, run_advice_quality_gate.parse_args([]))

    assert api["skipped_setup_dependent_count"] == 1
    assert report["api_skipped_setup_dependent_case_ids"] == ["setup_case"]


def test_advice_gate_seeds_setup_dependent_fixture(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")
    calls = []

    def fake_post(url, payload):
        calls.append(url)
        if url.endswith("/debug/advice-fixture-seed"):
            return {"spot_id": "spot_1", "solution_id": "solution_1", "config_id": "config_1"}
        return {"status": "ready", "source": "library", "best_action": None}

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)

    api = run_advice_quality_gate.run_api_smoke("http://api.test", seed_setup_fixtures=True)

    assert api["exit_code"] == 0
    assert api["seed_enabled"] is True
    assert api["seeded_count"] == 1
    assert any(url.endswith("/debug/advice-fixture-seed") for url in calls)


def test_advice_gate_cleans_seeded_setup_dependent_fixture(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")
    calls = []

    def fake_post(url, payload):
        calls.append((url, payload))
        if url.endswith("/debug/advice-fixture-seed"):
            return {"spot_id": "spot_1", "solution_id": "solution_1", "config_id": "config_1", "status": "seeded"}
        if url.endswith("/debug/advice-fixture-cleanup"):
            return {"case_id": "setup_case", "solution_id": "solution_1", "cleanup_mode": "noop", "status": "noop"}
        return {"status": "ready", "source": "library", "best_action": None}

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)

    api = run_advice_quality_gate.run_api_smoke(
        "http://api.test",
        seed_setup_fixtures=True,
        cleanup_seeded_fixtures=True,
        cleanup_mode="noop",
        cleanup_tag="test_gate",
        seed_run_id="run_1",
    )

    cleanup_calls = [payload for url, payload in calls if url.endswith("/debug/advice-fixture-cleanup")]
    assert api["exit_code"] == 0
    assert api["cleanup_enabled"] is True
    assert api["cleanup_count"] == 1
    assert cleanup_calls[0]["cleanup_mode"] == "noop"
    assert cleanup_calls[0]["cleanup_tag"] == "test_gate"
    assert cleanup_calls[0]["seed_run_id"] == "run_1"


def test_advice_gate_sends_debug_token_for_seed_and_cleanup(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")
    headers_seen = []

    def fake_post(url, payload, headers=None):
        headers_seen.append((url, headers or {}))
        if url.endswith("/debug/advice-fixture-seed"):
            return {"spot_id": "spot_1", "solution_id": "solution_1", "config_id": "config_1", "status": "seeded"}
        if url.endswith("/debug/advice-fixture-cleanup"):
            return {"case_id": "setup_case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded", "status": "deleted"}
        return {"status": "ready", "source": "library", "best_action": None}

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)

    api = run_advice_quality_gate.run_api_smoke(
        "http://api.test",
        seed_setup_fixtures=True,
        cleanup_seeded_fixtures=True,
        debug_token="secret-token",
    )

    debug_headers = [headers for url, headers in headers_seen if "/debug/advice-fixture-" in url]
    assert api["exit_code"] == 0
    assert api["debug_token_configured"] is True
    assert debug_headers
    assert all(headers.get("X-Debug-Token") == "secret-token" for headers in debug_headers)


def test_advice_gate_report_masks_debug_token(monkeypatch, tmp_path):
    fixture = tmp_path / "case.json"
    fixture.write_text(json.dumps({"case_id": "case", "request": {}, "expected": {}}), encoding="utf-8")
    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    args = run_advice_quality_gate.parse_args(["--debug-token", "super-secret", "--cleanup-seeded-fixtures"])

    report = run_advice_quality_gate.build_dry_run_report(args)
    rendered = json.dumps(report) + run_advice_quality_gate.render_markdown(report)

    assert report["debug_token_configured"] is True
    assert report["options"]["debug_token_configured"] is True
    assert "super-secret" not in rendered


def test_advice_gate_fetches_debug_audit(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")
    audit_urls = []

    def fake_post(url, payload, headers=None):
        if url.endswith("/debug/advice-fixture-seed"):
            return {"spot_id": "spot_1", "solution_id": "solution_1", "config_id": "config_1", "status": "seeded"}
        if url.endswith("/debug/advice-fixture-cleanup"):
            return {"case_id": "setup_case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded", "status": "deleted"}
        return {"status": "ready", "source": "library", "best_action": None}

    def fake_get(url, headers=None):
        audit_urls.append((url, headers or {}))
        return {
            "total_count": 2,
            "action_counts": {"cleanup": 1, "seed": 1},
            "status_counts": {"deleted": 1, "seeded": 1},
            "success_count": 2,
            "failure_count": 0,
            "case_ids": ["setup_case"],
            "seed_run_ids": ["run_1"],
            "latest_event_at": "2026-01-01T00:00:00",
            "events": [
                {"event_id": "event_1", "action": "cleanup", "case_id": "setup_case", "result_status": "deleted", "success": True, "solution_id": "solution_1"},
                {"event_id": "event_2", "action": "seed", "case_id": "setup_case", "result_status": "seeded", "success": True, "solution_id": "solution_1"},
            ],
        }

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)
    monkeypatch.setattr(run_advice_quality_gate, "get_json", fake_get)

    api = run_advice_quality_gate.run_api_smoke(
        "http://api.test",
        seed_setup_fixtures=True,
        cleanup_seeded_fixtures=True,
        fetch_debug_audit=True,
        debug_token="secret-token",
        seed_run_id="run_1",
    )

    assert api["exit_code"] == 0
    assert api["audit_lookup_enabled"] is True
    assert api["audit_event_count"] == 2
    assert api["audit_summary"]["action_counts"] == {"cleanup": 1, "seed": 1}
    assert api["audit_events_summary"][0]["result_status"] == "deleted"
    assert "/debug/advice-fixture-audit/summary?" in audit_urls[0][0]
    assert "seed_run_id=run_1" in audit_urls[0][0]
    assert audit_urls[0][1]["X-Debug-Token"] == "secret-token"


def test_advice_gate_audit_fetch_falls_back_to_raw(monkeypatch):
    calls = []

    def fake_get(url, headers=None):
        calls.append(url)
        if "/debug/advice-fixture-audit/summary?" in url:
            raise RuntimeError("summary unavailable")
        return {
            "total_count": 1,
            "events": [
                {"event_id": "event_1", "action": "seed", "case_id": "setup_case", "result_status": "seeded", "success": True, "solution_id": "solution_1"},
            ],
        }

    monkeypatch.setattr(run_advice_quality_gate, "get_json", fake_get)

    audit = run_advice_quality_gate.fetch_advice_fixture_audit("http://api.test", "run_1", None)

    assert audit["event_count"] == 1
    assert audit["summary"]["status_counts"] == {"seeded": 1}
    assert audit["warnings"]
    assert "/debug/advice-fixture-audit/summary?" in calls[0]
    assert "/debug/advice-fixture-audit?" in calls[1]


def test_advice_gate_markdown_contains_audit_summary():
    report = {
        "status": "PASS",
        "mode": "run",
        "generated_at": "2026-01-01T00:00:00",
        "fixture_tests": {"exit_code": 0, "passed": 1, "failed": 0, "skipped": 0},
        "api_smoke": {"total": 1, "passed": 1, "failed": 0, "items": []},
        "audit_event_count": 2,
        "audit_summary": {
            "total_count": 2,
            "success_count": 2,
            "failure_count": 0,
            "action_counts": {"cleanup": 1, "seed": 1},
            "status_counts": {"deleted": 1, "seeded": 1},
            "case_ids": ["setup_case"],
        },
    }

    markdown = run_advice_quality_gate.render_markdown(report)

    assert "### Audit Summary" in markdown
    assert "Actions: cleanup=1, seed=1" in markdown
    assert "Statuses: deleted=1, seeded=1" in markdown


def test_advice_gate_history_entry_is_compact_and_safe():
    report = {
        "generated_at": "2026-01-01T00:00:00",
        "status": "PASS",
        "exit_code": 0,
        "fixture_count": 2,
        "api_case_count": 1,
        "api_seed_enabled": True,
        "api_seeded_count": 1,
        "cleanup_enabled": True,
        "cleanup_count": 1,
        "audit_lookup_enabled": True,
        "audit_event_count": 2,
        "audit_summary": {
            "action_counts": {"seed": 1, "cleanup": 1},
            "status_counts": {"seeded": 1, "deleted": 1},
            "success_count": 2,
            "failure_count": 0,
            "case_ids": ["case"],
            "events": [{"large": "ignored"}],
        },
        "api_skipped_setup_dependent_count": 0,
        "fixture_tests": {"passed": 2, "failed": 0, "skipped": 0, "stdout_tail": "secret stdout"},
        "api_smoke": {"passed": 1, "failed": 0},
        "options": {"debug_token": "super-secret"},
    }

    entry = run_advice_quality_gate.build_history_entry(report)
    rendered = json.dumps(entry)

    assert entry["fixture_count"] == 2
    assert entry["audit_summary"]["status_counts"] == {"seeded": 1, "deleted": 1}
    assert "super-secret" not in rendered
    assert "secret stdout" not in rendered
    assert "events" not in entry["audit_summary"]


def test_advice_gate_append_history_creates_and_limits_file(tmp_path):
    history_path = tmp_path / "history.json"

    for index in range(3):
        run_advice_quality_gate.append_history(
            str(history_path),
            {"generated_at": f"run_{index}", "fixture_count": index},
            limit=2,
        )

    history = json.loads(history_path.read_text(encoding="utf-8"))
    assert history["version"] == 1
    assert [run["generated_at"] for run in history["runs"]] == ["run_1", "run_2"]


def test_advice_gate_compare_with_previous_counts_deltas():
    history = {
        "version": 1,
        "runs": [
            {
                "generated_at": "previous",
                "fixture_count": 2,
                "api_case_count": 1,
                "audit_event_count": 2,
                "cleanup_count": 1,
                "fixture_tests": {"failed": 1, "skipped": 0},
                "api_smoke": {"failed": 0},
                "audit_summary": {"status_counts": {"seeded": 1}},
            }
        ],
    }
    current = {
        "fixture_count": 3,
        "api_case_count": 1,
        "audit_event_count": 4,
        "cleanup_count": 2,
        "fixture_tests": {"failed": 0, "skipped": 1},
        "api_smoke": {"failed": 1},
        "audit_summary": {"status_counts": {"seeded": 2, "deleted": 2}},
    }

    comparison = run_advice_quality_gate.compare_with_previous(history, current)

    assert comparison["has_previous"] is True
    assert comparison["fixture_count_delta"] == 1
    assert comparison["fixture_failed_delta"] == -1
    assert comparison["fixture_skipped_delta"] == 1
    assert comparison["api_failed_delta"] == 1
    assert comparison["audit_event_count_delta"] == 2
    assert comparison["status_count_delta"] == {"deleted": 2, "seeded": 1}


def test_advice_gate_compare_history_without_previous_does_not_fail(tmp_path):
    args = run_advice_quality_gate.parse_args(["--dry-run", "--compare-history", "--history-json", str(tmp_path / "missing.json")])
    report = {"status": "DRY_RUN", "exit_code": 0, "generated_at": "now", "fixture_tests": {}}

    run_advice_quality_gate.attach_history_state(report, args, append=False)

    assert report["history_comparison"]["enabled"] is True
    assert report["history_comparison"]["has_previous"] is False


def test_advice_gate_markdown_contains_history_comparison():
    report = {
        "status": "PASS",
        "mode": "run",
        "generated_at": "2026-01-01T00:00:00",
        "fixture_tests": {"exit_code": 0, "passed": 1, "failed": 0, "skipped": 0},
        "api_smoke": {"total": 1, "passed": 1, "failed": 0, "items": []},
        "history_comparison": {
            "enabled": True,
            "has_previous": True,
            "previous_generated_at": "previous",
            "fixture_count_delta": 1,
            "api_case_count_delta": 0,
            "fixture_failed_delta": -1,
            "fixture_skipped_delta": 0,
            "api_failed_delta": 0,
            "audit_event_count_delta": 2,
            "cleanup_count_delta": 1,
            "status_count_delta": {"seeded": 1},
        },
    }

    markdown = run_advice_quality_gate.render_markdown(report)

    assert "## History Comparison" in markdown
    assert "Fixture delta: +1" in markdown
    assert "Fixture failed delta: -1" in markdown
    assert "Status deltas: seeded=+1" in markdown


def test_advice_gate_history_guard_policy_defaults():
    args = run_advice_quality_gate.parse_args(["--history-guard"])

    policy = run_advice_quality_gate.build_history_guard_policy(args)

    assert policy["enabled"] is True
    assert policy["mode"] == "warn"
    assert policy["max_fixture_failed_delta"] == 0
    assert policy["forbidden_audit_statuses"] == []


def test_advice_gate_history_guard_disabled_passes():
    policy = {"enabled": False, "mode": "warn"}

    guard = run_advice_quality_gate.evaluate_history_guard({}, policy)

    assert guard["passed"] is True
    assert guard["violations"] == []


def test_advice_gate_history_guard_detects_delta_violations():
    report = {
        "history_comparison": {
            "has_previous": True,
            "fixture_failed_delta": 1,
            "api_failed_delta": 1,
            "fixture_skipped_delta": 1,
        },
        "audit_summary": {"failure_count": 0, "status_counts": {}},
        "cleanup_failures": [],
    }
    policy = {
        "enabled": True,
        "mode": "warn",
        "max_fixture_failed_delta": 0,
        "max_api_failed_delta": 0,
        "max_fixture_skipped_delta": 0,
        "max_audit_failure_count": 0,
        "max_cleanup_failure_count": 0,
        "forbidden_audit_statuses": [],
    }

    guard = run_advice_quality_gate.evaluate_history_guard(report, policy)
    codes = [item["code"] for item in guard["violations"]]

    assert guard["passed"] is False
    assert codes == ["fixture_failed_delta", "api_failed_delta", "fixture_skipped_delta"]


def test_advice_gate_history_guard_detects_absolute_violations():
    report = {
        "history_comparison": {"has_previous": False},
        "audit_summary": {"failure_count": 1, "status_counts": {"skipped": 2}},
        "cleanup_failures": [{"case_id": "case"}],
    }
    policy = {
        "enabled": True,
        "mode": "warn",
        "max_fixture_failed_delta": 0,
        "max_api_failed_delta": 0,
        "max_fixture_skipped_delta": 0,
        "max_audit_failure_count": 0,
        "max_cleanup_failure_count": 0,
        "forbidden_audit_statuses": ["skipped"],
    }

    guard = run_advice_quality_gate.evaluate_history_guard(report, policy)
    codes = [item["code"] for item in guard["violations"]]

    assert "audit_failure_count" in codes
    assert "cleanup_failure_count" in codes
    assert "forbidden_audit_status" in codes


def test_advice_gate_history_guard_warn_mode_does_not_change_exit_code(tmp_path):
    args = run_advice_quality_gate.parse_args(["--history-guard", "--history-guard-mode", "warn"])
    report = {
        "status": "PASS",
        "exit_code": 0,
        "history_comparison": {"has_previous": True, "fixture_failed_delta": 1, "api_failed_delta": 0, "fixture_skipped_delta": 0},
        "audit_summary": {"failure_count": 0, "status_counts": {}},
        "cleanup_failures": [],
    }

    run_advice_quality_gate.apply_history_guard(report, args)

    assert report["history_guard"]["passed"] is False
    assert report["status"] == "PASS"
    assert report["exit_code"] == 0


def test_advice_gate_history_guard_fail_mode_changes_exit_code():
    args = run_advice_quality_gate.parse_args(["--history-guard", "--history-guard-mode", "fail"])
    report = {
        "status": "PASS",
        "exit_code": 0,
        "history_comparison": {"has_previous": True, "fixture_failed_delta": 1, "api_failed_delta": 0, "fixture_skipped_delta": 0},
        "audit_summary": {"failure_count": 0, "status_counts": {}},
        "cleanup_failures": [],
    }

    run_advice_quality_gate.apply_history_guard(report, args)

    assert report["status"] == "FAIL"
    assert report["exit_code"] == 1


def test_advice_gate_main_returns_history_guard_fail_exit_code(monkeypatch, tmp_path):
    fixture = tmp_path / "case.json"
    fixture.write_text(json.dumps({"case_id": "case", "request": {}, "expected": {}}), encoding="utf-8")
    history_path = tmp_path / "history.json"
    history_path.write_text(json.dumps({
        "version": 1,
        "runs": [
            {
                "generated_at": "previous",
                "fixture_count": 1,
                "api_case_count": 0,
                "audit_event_count": 0,
                "cleanup_count": 0,
                "fixture_tests": {"failed": 0, "skipped": 0},
                "api_smoke": {"failed": 0},
                "audit_summary": {"status_counts": {}},
            }
        ],
    }), encoding="utf-8")

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "run_fixture_tests", lambda pytest_args="", require_fixtures=False: {"exit_code": 0, "passed": 1, "failed": 1, "skipped": 0})

    code = run_advice_quality_gate.main([
        "--skip-api",
        "--compare-history",
        "--history-guard",
        "--history-guard-mode",
        "fail",
        "--history-json",
        str(history_path),
    ])

    assert code == 1


def test_advice_gate_markdown_contains_history_guard():
    report = {
        "status": "PASS",
        "mode": "run",
        "generated_at": "2026-01-01T00:00:00",
        "fixture_tests": {"exit_code": 0, "passed": 1, "failed": 0, "skipped": 0},
        "api_smoke": {"total": 1, "passed": 1, "failed": 0, "items": []},
        "history_guard": {
            "enabled": True,
            "mode": "warn",
            "passed": False,
            "violations": [{"code": "fixture_failed_delta", "message": "fixture failed"}],
        },
    }

    markdown = run_advice_quality_gate.render_markdown(report)

    assert "## History Guard" in markdown
    assert "Mode: warn" in markdown
    assert "- fixture_failed_delta: fixture failed" in markdown


def test_advice_gate_audit_fetch_failure_is_warning(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")

    def fake_post(url, payload, headers=None):
        if url.endswith("/debug/advice-fixture-seed"):
            return {"spot_id": "spot_1", "solution_id": "solution_1", "config_id": "config_1", "status": "seeded"}
        if url.endswith("/debug/advice-fixture-cleanup"):
            return {"case_id": "setup_case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded", "status": "deleted"}
        return {"status": "ready", "source": "library", "best_action": None}

    def fake_get(url, headers=None):
        raise RuntimeError("audit offline")

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)
    monkeypatch.setattr(run_advice_quality_gate, "get_json", fake_get)

    api = run_advice_quality_gate.run_api_smoke(
        "http://api.test",
        seed_setup_fixtures=True,
        cleanup_seeded_fixtures=True,
        fetch_debug_audit=True,
    )

    assert api["exit_code"] == 0
    assert api["audit_warnings"] == ["audit offline"]


def test_advice_gate_cleanup_failure_fails_api_smoke(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")

    def fake_post(url, payload):
        if url.endswith("/debug/advice-fixture-seed"):
            return {"spot_id": "spot_1", "solution_id": "solution_1", "config_id": "config_1", "status": "seeded"}
        if url.endswith("/debug/advice-fixture-cleanup"):
            return {"case_id": "setup_case", "solution_id": "solution_1", "cleanup_mode": "delete_seeded", "status": "skipped", "warnings": ["tag mismatch"]}
        return {"status": "ready", "source": "library", "best_action": None}

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)

    api = run_advice_quality_gate.run_api_smoke(
        "http://api.test",
        seed_setup_fixtures=True,
        cleanup_seeded_fixtures=True,
    )

    assert api["exit_code"] == 1
    assert api["cleanup_failures"]


def test_advice_gate_seed_failure_fails_api_smoke(monkeypatch, tmp_path):
    fixture = tmp_path / "setup_case.json"
    fixture.write_text(json.dumps({
        "case_id": "setup_case",
        "setup_solution": {"source": "solver"},
        "request": {"situation": {"hero_cards": ["Ah", "Kh"]}, "settings": {}, "solver_kind": "texas_solver", "config_name": "test"},
        "expected": {"status": "ready", "source": "library", "requires_best_action": False},
    }), encoding="utf-8")

    def fake_post(url, payload):
        raise RuntimeError("seed disabled")

    monkeypatch.setattr(run_advice_quality_gate, "DEFAULT_FIXTURE_DIR", tmp_path)
    monkeypatch.setattr(run_advice_quality_gate, "post_json", fake_post)

    api = run_advice_quality_gate.run_api_smoke("http://api.test", seed_setup_fixtures=True)

    assert api["exit_code"] == 1
    assert api["seed_failures"]
    assert api["failed"] == 1


def test_export_advice_fixture_setup_dependent_skips_api(tmp_path):
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps({"situation": {"hero_cards": ["Ah", "Kh"]}}), encoding="utf-8")

    code = export_advice_fixture.main([
        "--case-id",
        "setup_case",
        "--description",
        "setup",
        "--request-json",
        str(request_path),
        "--expected-status",
        "similar",
        "--expected-source",
        "similar_library",
        "--requires-best-action",
        "true",
        "--setup-dependent",
        "--out-dir",
        str(tmp_path),
    ])

    assert code == 0
    fixture = json.loads((tmp_path / "setup_case.json").read_text(encoding="utf-8"))
    assert fixture["api_smoke"] is False
    assert "Setup-dependent" in fixture["notes"]
