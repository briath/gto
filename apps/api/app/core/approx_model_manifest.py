from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable


MANIFEST_SCHEMA = "pokerbot.approx-model-manifest.v1"


def build_approx_model_manifest(
    *,
    model_path: Path,
    dataset_path: Path,
    split_dir: Path,
    report_paths: Iterable[Path] = (),
    shadow_evaluated: bool = False,
) -> Dict[str, Any]:
    splits = {}
    for name in ("train", "validation", "test", "shadow"):
        path = split_dir / f"{name}.jsonl"
        if path.exists():
            splits[name] = _jsonl_ref(path)
    return {
        "schema": MANIFEST_SCHEMA,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "model": _file_ref(model_path),
        "dataset": _jsonl_ref(dataset_path),
        "splits": splits,
        "reports": [_file_ref(path) for path in report_paths if path.exists()],
        "shadow_policy": {
            "reserved": "shadow" in splits,
            "evaluated": shadow_evaluated,
            "rule": "Do not evaluate the shadow split until model configuration and acceptance thresholds are frozen.",
        },
    }


def write_approx_model_manifest(output_path: Path, manifest: Dict[str, Any]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _jsonl_ref(path: Path) -> Dict[str, Any]:
    ref = _file_ref(path)
    ref["row_count"] = sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    return ref


def _file_ref(path: Path) -> Dict[str, Any]:
    return {
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "size_bytes": path.stat().st_size,
    }
