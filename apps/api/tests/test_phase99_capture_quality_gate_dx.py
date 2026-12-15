import json

from scripts import run_capture_quality_gate


def test_dry_run_does_not_execute_fixture_or_api(monkeypatch, tmp_path):
    def fail_fixture(*args, **kwargs):
        raise AssertionError("fixture tests should not run in dry-run mode")

    def fail_api(*args, **kwargs):
        raise AssertionError("API should not be called in dry-run mode")

    monkeypatch.setattr(run_capture_quality_gate, "run_fixture_tests", fail_fixture)
    monkeypatch.setattr(run_capture_quality_gate, "fetch_api_quality", fail_api)

    report_path = tmp_path / "dry.json"
    code = run_capture_quality_gate.main(["--dry-run", "--report-json", str(report_path)])

    assert code == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["status"] == "DRY_RUN"
    assert "fixture_command" in report["planned"]
    assert len(report["planned"]["api_calls"]) == 3


def test_require_fixtures_fails_when_corpus_is_missing(monkeypatch):
    monkeypatch.setattr(run_capture_quality_gate, "fixture_files_exist", lambda: False)

    result = run_capture_quality_gate.run_fixture_tests(require_fixtures=True)

    assert result["exit_code"] == 1
    assert result["failed"] == 1
    assert "--require-fixtures" in result["stdout_tail"]


def test_markdown_contains_checks_failures_and_stdout():
    report = {
        "status": "FAIL",
        "generated_at": "2026-05-22T00:00:00",
        "mode": "run",
        "options": {"skip_api": False, "allow_warning": False, "require_fixtures": True},
        "fixture_tests": {"exit_code": 1, "passed": 2, "failed": 1, "skipped": 0, "stdout_tail": "fixture failed"},
        "api_gate": {
            "status": "fail",
            "score": 80,
            "recommendation": "fix cases",
            "checks": [{"name": "min_cases", "status": "fail", "expected": "10", "actual": "3", "message": "too few"}],
        },
        "failures": {"items": [{"case_id": "case_1", "case_type": "parser", "failures": ["bad action"], "suggested_fix": "update parser"}]},
    }

    markdown = run_capture_quality_gate.render_markdown(report)

    assert "| Check | Status | Expected | Actual | Message |" in markdown
    assert "| min_cases | fail | 10 | 3 | too few |" in markdown
    assert "| case_1 | parser | bad action | update parser |" in markdown
    assert "```text\nfixture failed\n```" in markdown


def test_fixture_test_command_includes_extra_pytest_args():
    command = run_capture_quality_gate.fixture_test_command("-k parser --maxfail=1")

    assert command[:3][-2:] == ["-m", "pytest"]
    assert "apps/api/tests/test_capture_regression_fixtures.py" in command
    assert "-k" in command
    assert "parser" in command
