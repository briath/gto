import json
import subprocess
import sys
from pathlib import Path

from app.core.decision_response_compact import compact_decision_json_response
from app.models.schemas import DecisionActionOption, DecisionJsonResponse


ROOT = Path(__file__).resolve().parents[3]


def test_compact_decision_response_removes_heavy_nested_payload():
    best = DecisionActionOption(
        action_type="check",
        label="Check",
        amount=0,
        ev_bb=-0.1,
        ev_delta_from_best=0,
        frequency_percent=100,
        profitability_percent=-1,
        verdict="best",
        category="best",
        summary_ru="Best",
        is_best=True,
    )
    response = DecisionJsonResponse(
        status="ready",
        source="library",
        confidence=0.8,
        confidence_level="high",
        best_action=best,
        actions=[best],
        summary_ru="Summary",
        explanation_ru="Explanation",
        advisor_response=None,
        derived_input={"stack_pressure": {"hero_stack_bb": 20}},
    )

    compact = compact_decision_json_response(response)

    assert compact["best_action"]["label"] == "Check"
    assert compact["stack_pressure"]["hero_stack_bb"] == 20
    assert "advisor_response" not in compact
    assert "normalized_spot" not in compact


def test_answer_from_json_cli_compact_outputs_small_contract():
    completed = subprocess.run(
        [sys.executable, "scripts/answer_from_json.py", "examples/decision_json/btn_vs_bb_flop_ready.json", "--compact"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert "status" in body
    assert "summary_ru" in body
    assert "advisor_response" not in body


def test_kb_smoke_cli_compact_outputs_json_contract():
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/smoke_decision_json_from_kb.py",
            "--config",
            "config/kb_seed/btn_vs_bb_flop_mass_1000.json",
            "--compact",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert "status" in body
    if body["status"] != "no_sample":
        assert "summary_ru" in body
        assert "advisor_response" not in body
