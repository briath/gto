from pathlib import Path

import pytest

from app.core.colab_bundle_prepare import prepare_colab_bundle
from app.core.kb_seed_pack import load_seed_config, run_seed_pack
from app.db.session import SessionLocal


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_colab_prepare_blocks_second_active_bundle_by_default(tmp_path):
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        first = prepare_colab_bundle(
            db,
            tmp_path,
            batch_id=build.batch_id,
            output_name="one.json",
            worker_id="colab-one",
            max_items=1,
        )
        with pytest.raises(ValueError, match="active remote bundle"):
            prepare_colab_bundle(
                db,
                tmp_path,
                batch_id=build.batch_id,
                output_name="two.json",
                worker_id="colab-two",
                max_items=1,
            )

    assert first["task_count"] == 1


def test_colab_prepare_can_explicitly_allow_concurrent_bundle(tmp_path):
    config = load_seed_config(str(CONFIG))
    with SessionLocal() as db:
        build = run_seed_pack(db, config, mode="build", limit=2)
        prepare_colab_bundle(db, tmp_path, batch_id=build.batch_id, output_name="one.json", worker_id="one", max_items=1)
        second = prepare_colab_bundle(
            db,
            tmp_path,
            batch_id=build.batch_id,
            output_name="two.json",
            worker_id="two",
            max_items=1,
            allow_concurrent=True,
        )

    assert second["task_count"] == 1
