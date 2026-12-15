import json
import zipfile

from app.core.colab_drive_queue import stage_colab_drive_plan, sync_colab_drive_results


def test_drive_queue_stages_lane_notebooks_and_syncs_results(tmp_path):
    source_dir = tmp_path / "remote_io"
    drive_dir = tmp_path / "drive"
    inbox_dir = tmp_path / "inbox"
    source_dir.mkdir()
    with zipfile.ZipFile(source_dir / "pokerbot_colab_worker.zip", "w") as archive:
        archive.writestr("README.md", "worker")
    (source_dir / "lane01.json").write_text('{"bundle_id":"one"}', encoding="utf-8")
    plan_path = source_dir / "round.plan.json"
    plan_path.write_text(
        json.dumps(
            {
                "schema": "pokerbot.parallel-colab-plan.v1",
                "plan_id": "round",
                "worker_zip": "pokerbot_colab_worker.zip",
                "lanes": [
                    {
                        "lane_id": "lane01",
                        "bundle_file": "lane01.json",
                        "expected_result_file": "lane01.result.json",
                        "task_count": 2,
                        "workers": 2,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    staged = stage_colab_drive_plan(plan_path=plan_path, source_dir=source_dir, drive_dir=drive_dir)
    notebook = json.loads((drive_dir / "notebooks" / "lane01.drive.ipynb").read_text(encoding="utf-8"))
    notebook_source = "".join(cell_source for cell in notebook["cells"] for cell_source in cell["source"])

    assert staged["lane_count"] == 1
    assert (drive_dir / "input" / "pokerbot_colab_worker.zip").exists()
    assert (drive_dir / "input" / "lane01.json").exists()
    assert "drive.mount('/content/drive')" in notebook_source
    assert "BUNDLE_FILE = 'lane01.json'" in notebook_source
    assert "files.upload" not in notebook_source
    assert "files.download" not in notebook_source

    (drive_dir / "results" / "lane01.result.json").write_text('{"result":"ok"}', encoding="utf-8")
    first = sync_colab_drive_results(drive_dir=drive_dir, inbox_dir=inbox_dir)
    second = sync_colab_drive_results(drive_dir=drive_dir, inbox_dir=inbox_dir)
    assert first["copied_file_count"] == 1
    assert second["unchanged_file_count"] == 1
