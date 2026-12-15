import json
from pathlib import Path

from app.core.solver_quality import attach_quality_metadata
from app.core.training_dataset_export import DATASET_SCHEMA, export_solver_training_dataset
from app.db.repositories import create_or_get_solver_config_version, create_or_get_spot_definition, create_or_update_solution_record
from app.db.session import SessionLocal
from app.models.schemas import SolverSettings
from app.solvers.external_solver import ExternalSolverAdapter
from app.core.kb_seed_pack import generate_seed_situations, load_seed_config


ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config" / "kb_seed" / "btn_vs_bb_flop_seed.json"


def test_training_dataset_exports_validated_real_ev_rows(tmp_path):
    situation = generate_seed_situations(load_seed_config(str(CONFIG)), limit=1)[0].situation
    analysis = ExternalSolverAdapter().solve(situation)
    metadata = {
        **(analysis.metadata or {}),
        "solver_kind": "texas_solver",
        "real_solver": True,
        "has_real_ev": True,
        "ev_source": "texas_solver_action_evs",
    }
    analysis = attach_quality_metadata(analysis.model_copy(update={"metadata": metadata}), situation)
    output = tmp_path / "dataset.jsonl"

    with SessionLocal() as db:
        spot = create_or_get_spot_definition(db, situation)
        config = create_or_get_solver_config_version(db, SolverSettings(), solver_kind="texas_solver")
        create_or_update_solution_record(db, spot.spot_id, config.config_id, analysis)
        manifest = export_solver_training_dataset(db, output, include_warning=True)

    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert manifest["schema"] == DATASET_SCHEMA
    assert manifest["row_count"] == 1
    assert rows[0]["schema"] == DATASET_SCHEMA
    assert rows[0]["ev_source"] == "texas_solver_action_evs"
    assert rows[0]["action_evaluations"]
