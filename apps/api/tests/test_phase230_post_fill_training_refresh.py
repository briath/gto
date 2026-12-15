from app.core.post_fill_training_refresh import build_training_refresh_commands


def test_post_fill_training_refresh_preserves_shadow_and_offline_quality_gate():
    commands = build_training_refresh_commands()
    rendered = [" ".join(command) for command in commands]

    assert "scripts/export_solver_training_dataset.py" in rendered[0]
    assert "--with-shadow" in rendered[1]
    assert "shadow_splits/train.jsonl" in rendered[2]
    assert "--max-iter 1200" in rendered[2]
    assert "shadow_splits/test.jsonl" in rendered[3]
    assert "scripts/check_approx_model_quality.py" in rendered[5]
    assert "btn_vs_bb_flop_corrected_v1.manifest.json" in rendered[6]
