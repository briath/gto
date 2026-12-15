from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_fill_launcher_avoids_duplicate_background_workers():
    script = (ROOT / "scripts" / "start_kb_mass_fill.ps1").read_text(encoding="utf-8")

    pid_check = script.index("Get-Process -Id $existingPid")
    docker_check = script.index("scripts\\check_docker_runtime.py")

    assert pid_check < docker_check
    assert "KB mass fill already runs pid=$existingPid" in script
    assert "exit 0" in script[pid_check:docker_check]
