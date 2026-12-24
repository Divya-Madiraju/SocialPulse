"""ML model registry helper managing persisted artifacts and evaluation benchmarks."""

from pathlib import Path
from typing import Any

from nlp_engine.sentiment.comparator import compare_sentiment_models


def run_and_catalog_benchmarks(
    *,
    eval_csv_path: str | Path = "datasets/sentiment_eval.csv",
    artifacts_dir: str | Path = "ml_models/artifacts",
    version: str = "1.0.0",
) -> dict[str, Any]:
    """Train, cross-validate, persist artifacts, and return catalog-ready evaluation entries."""
    report = compare_sentiment_models(eval_csv_path=eval_csv_path, artifacts_dir=artifacts_dir)
    for model in report["models"]:
        model["version"] = version
        artifact_file = Path(artifacts_dir) / f"sentiment_{model['model_name']}.joblib"
        model["artifact_path"] = str(artifact_file) if artifact_file.exists() else None
    return report
