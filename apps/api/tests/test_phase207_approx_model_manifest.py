from app.core.approx_model_manifest import MANIFEST_SCHEMA, build_approx_model_manifest, write_approx_model_manifest


def test_model_manifest_records_hashes_rows_and_unopened_shadow(tmp_path):
    model = tmp_path / "model.joblib"
    dataset = tmp_path / "dataset.jsonl"
    splits = tmp_path / "splits"
    report = tmp_path / "report.json"
    model.write_bytes(b"model")
    dataset.write_text('{"row":1}\n{"row":2}\n', encoding="utf-8")
    splits.mkdir()
    (splits / "train.jsonl").write_text('{"row":1}\n', encoding="utf-8")
    (splits / "shadow.jsonl").write_text('{"row":2}\n', encoding="utf-8")
    report.write_text("{}", encoding="utf-8")

    manifest = build_approx_model_manifest(
        model_path=model,
        dataset_path=dataset,
        split_dir=splits,
        report_paths=[report],
    )
    output = tmp_path / "manifest.json"
    write_approx_model_manifest(output, manifest)

    assert manifest["schema"] == MANIFEST_SCHEMA
    assert manifest["dataset"]["row_count"] == 2
    assert manifest["splits"]["shadow"]["row_count"] == 1
    assert manifest["shadow_policy"]["reserved"] is True
    assert manifest["shadow_policy"]["evaluated"] is False
    assert len(manifest["model"]["sha256"]) == 64
    assert output.exists()
