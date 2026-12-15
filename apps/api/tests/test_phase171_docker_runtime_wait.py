from types import SimpleNamespace

from app.core.docker_runtime import wait_for_docker_runtime


def test_wait_for_docker_runtime_returns_ready_after_retry():
    results = iter(
        [
            SimpleNamespace(returncode=1, stdout="", stderr="not ready"),
            SimpleNamespace(returncode=0, stdout="26.1.0\n", stderr=""),
        ]
    )
    sleeps = []

    report = wait_for_docker_runtime(
        wait_seconds=30,
        interval_seconds=0.01,
        runner=lambda *args, **kwargs: next(results),
        sleeper=sleeps.append,
    )

    assert report["ready"] is True
    assert report["attempts"] == 2
    assert report["server_version"] == "26.1.0"
    assert sleeps == [0.01]


def test_wait_for_docker_runtime_reports_failure_without_wait():
    report = wait_for_docker_runtime(
        wait_seconds=0,
        runner=lambda *args, **kwargs: SimpleNamespace(returncode=1, stdout="", stderr="pipe unavailable"),
    )

    assert report["ready"] is False
    assert report["attempts"] == 1
    assert "pipe unavailable" in report["error"]
