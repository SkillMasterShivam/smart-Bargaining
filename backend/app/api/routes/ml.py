"""Read-only status for locally trained demand-model artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api/ml", tags=["ml"])

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_ARTIFACTS_DIR = _PROJECT_ROOT / "ml" / "artifacts"
_RAW_DIR = _PROJECT_ROOT / "data" / "raw" / "favorita"


def _source_data_status() -> str:
    if (_RAW_DIR / "train.csv").is_file() and (_RAW_DIR / "items.csv").is_file():
        return "local_favorita_files_present"
    return "local_favorita_files_missing"


@router.get("/model-status")
def model_status() -> dict[str, Any]:
    """Describe a trained artifact without serving any forecast or recommendation."""
    model_path = _ARTIFACTS_DIR / "demand_model.joblib"
    metadata_path = _ARTIFACTS_DIR / "model_metadata.json"
    metadata: dict[str, Any] = {}
    if model_path.is_file() and metadata_path.is_file():
        try:
            loaded = json.loads(metadata_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and "training_timestamp" in loaded and "metrics" in loaded:
                metadata = loaded
        except (OSError, json.JSONDecodeError):
            metadata = {}
    trained = bool(metadata)
    return {
        "status": "trained" if trained else "not_trained",
        "model_available": trained,
        "model_version": metadata.get("model_version"),
        "training_timestamp": metadata.get("training_timestamp"),
        "source_data_status": _source_data_status(),
        "evaluation_metrics": metadata.get("metrics", {}),
    }
