import json

from scripts import run_capture_quality_gate


def test_quality_gate_parse_args():
    args = run_capture_quality_gate.parse_args(["--skip-api", "--allow-warning", "--report-json", "out.json", "--pytest-args", "-k parser"])
    assert args.skip_api is True
    assert args.allow_warning is True
    assert args.report_json == "out.json"
    assert args.pytest_args == "-k parser"


def test_parse_pytest_counts():
    counts = run_capture_quality_gate.parse_pytest_counts("10 passed, 2 skipped, 1 failed in 0.5s")
    assert counts == {"passed": 10, "failed": 1, "skipped": 2}


def test_calculate_status_pass_warning_and_fail():
    base = {"fixture_tests": {"exit_code": 0}}
    assert run_capture_quality_gate.calculate_status({**base, "api_gate": {"status": "pass"}})["exit_code"] == 0
    assert run_capture_quality_gate.calculate_status({**base, "api_gate": {"status": "warning"}}, allow_warning=True)["exit_code"] == 0
    assert run_capture_quality_gate.calculate_status({**base, "api_gate": {"status": "warning"}}, allow_warning=False)["exit_code"] == 1
    assert run_capture_quality_gate.calculate_status({**base, "api_gate": {"status": "fail"}})["exit_code"] == 1
    assert run_capture_quality_gate.calculate_status({"fixture_tests": {"exit_code": 1}, "api_gate": {"status": "pass"}})["exit_code"] == 1


def test_report_json_and_markdown_generation(tmp_path):
    report = run_capture_quality_gate.build_report(
        {"exit_code": 0, "passed": 1, "failed": 0, "skipped": 0, "stdout_tail": "ok"},
        {"quality_gate": {"status": "pass", "score": 100, "recommendation": "go"}, "inventory": {"total_cases": 1}, "failures": {"items": []}},
    )
    status = run_capture_quality_gate.calculate_status(report)
    report["status"] = status["status"]
    json_path = tmp_path / "gate.json"
    md_path = tmp_path / "gate.md"
    run_capture_quality_gate.write_reports(report, str(json_path), str(md_path))

    assert json.loads(json_path.read_text(encoding="utf-8"))["status"] == "PASS"
    assert "Capture Quality Gate Report" in md_path.read_text(encoding="utf-8")


def test_main_skip_api_uses_fixture_runner(monkeypatch, tmp_path):
    monkeypatch.setattr(run_capture_quality_gate, "run_fixture_tests", lambda pytest_args="", require_fixtures=False: {"exit_code": 0, "passed": 0, "failed": 0, "skipped": 1, "stdout_tail": "skipped"})
    code = run_capture_quality_gate.main(["--skip-api", "--report-json", str(tmp_path / "gate.json")])
    assert code == 0
