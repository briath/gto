from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


def test_colab_notebooks_download_lane_specific_result_names():
    for name in ("pokerbot_colab_solver_worker.ipynb", "pokerbot_colab_solver_worker_run.ipynb"):
        notebook = (ROOT / "notebooks" / name).read_text(encoding="utf-8")
        assert "f'{bundle_path.stem}.result.json'" in notebook
