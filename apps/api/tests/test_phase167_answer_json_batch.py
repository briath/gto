import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_answer_json_batch_outputs_summary_and_results():
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/answer_json_batch.py",
            "examples/decision_json/btn_vs_bb_flop_ready.json",
            "examples/decision_json/invalid_missing_stack.json",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["summary"]["total"] == 2
    assert len(body["results"]) == 2
    assert body["results"][0]["file"].endswith("btn_vs_bb_flop_ready.json")
    assert body["results"][1]["status"] == "invalid"


def test_answer_json_batch_exact_only_disables_similar_answers():
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/answer_json_batch.py",
            "examples/decision_json/btn_vs_bb_flop_ready.json",
            "--exact-only",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    body = json.loads(completed.stdout)
    assert body["summary"]["total"] == 1
    assert body["results"][0]["source"] != "similar_library"
