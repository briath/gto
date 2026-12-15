from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_kb_fill_launcher_runs_preflight_and_hidden_plan():
    script = (ROOT / "scripts" / "start_kb_mass_fill.ps1").read_text(encoding="utf-8")

    assert "scripts\\check_docker_runtime.py" in script
    assert "docker compose up -d postgres" in script
    assert "scripts\\check_kb_runtime_health.py" in script
    assert "--allow-failures" in script
    assert "scripts\\run_mass_seed_fill_plan.ps1" in script
    assert "-WindowStyle Hidden" in script
