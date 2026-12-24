"""ML model registry, trend prediction, anomaly detection, spam, toxicity, and pipeline endpoints."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.api.deps import require_org_id, require_permission
from backend.app.api.v1.nlp import run_nlp_batch_for_org
from backend.app.api.v1.trends import _load_records_with_sentiment
from backend.app.core.database import SessionLocal, get_db
from backend.app.models.identity import User
from backend.app.models.ml_quality import (
    AnomalyRecord,
    MLModelRecord,
    ModelEvaluation,
    SpamAnalysis,
    ToxicityResult,
)
from backend.app.workers.runner import job_runner
from intelligence.anomaly_detection.detector import detect_social_anomalies
from intelligence.ml_registry import run_and_catalog_benchmarks
from intelligence.spam_detection.detector import analyze_corpus_spam
from intelligence.spam_detection.toxicity import analyze_toxicity
from intelligence.trend_prediction.predictor import predict_emerging_trends
from nlp_engine.sentiment.ml_models import MLSentimentTrainer

models_router = APIRouter(prefix="/models", tags=["ML Models"])
ml_intel_router = APIRouter(tags=["AI/ML Intelligence"])


class PredictTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    model_key: str = Field(default="logistic_regression", pattern=r"^(logistic_regression|naive_bayes|svm)$")


@models_router.get("")
def list_models(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    models = db.scalars(select(MLModelRecord).where(MLModelRecord.organization_id == org_id)).all()
    evals = db.scalars(
        select(ModelEvaluation)
        .where(ModelEvaluation.organization_id == org_id)
        .order_by(ModelEvaluation.evaluated_at.desc())
        .limit(40)
    ).all()
    return {
        "models": [
            {
                "id": m.id,
                "name": m.name,
                "task_type": m.task_type,
                "algorithm": m.algorithm,
                "active_version": m.active_version,
                "description": m.description,
            }
            for m in models
        ],
        "evaluations": [
            {
                "id": e.id,
                "model_name": e.model_name,
                "version": e.version,
                "dataset_name": e.dataset_name,
                "accuracy": e.accuracy,
                "precision_macro": e.precision_macro,
                "recall_macro": e.recall_macro,
                "f1_macro": e.f1_macro,
                "confusion_matrix": e.confusion_matrix_json,
                "sample_count": e.sample_count,
                "evaluated_at": e.evaluated_at.isoformat(),
            }
            for e in evals
        ],
    }


@models_router.post("/train-benchmark")
def train_and_benchmark(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("models:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Train all traditional ML sentiment classifiers, evaluate with stratified CV, and record metrics."""
    report = run_and_catalog_benchmarks()
    for m in report["models"]:
        existing = db.scalar(
            select(MLModelRecord).where(
                MLModelRecord.organization_id == org_id,
                MLModelRecord.name == m["model_name"],
            )
        )
        if not existing:
            existing = MLModelRecord(
                organization_id=org_id,
                name=m["model_name"],
                task_type="sentiment",
                algorithm=m["model_name"],
                active_version=m["version"],
                description=f"Evaluation method: {m['evaluation_method']}",
            )
            db.add(existing)
            db.flush()
        db.add(
            ModelEvaluation(
                organization_id=org_id,
                model_id=existing.id,
                model_name=m["model_name"],
                version=m["version"],
                dataset_name=report["dataset"],
                accuracy=m["accuracy"],
                precision_macro=m["precision_macro"],
                recall_macro=m["recall_macro"],
                f1_macro=m["f1_macro"],
                confusion_matrix_json=m["confusion_matrix"],
                sample_count=m["sample_count"],
                artifact_path=m.get("artifact_path"),
            )
        )
    db.commit()
    return report


@models_router.post("/predict")
def predict_with_model(
    payload: PredictTextRequest,
    _: User = Depends(require_permission("analytics:read")),
) -> dict[str, Any]:
    trainer = MLSentimentTrainer()
    if trainer.load_model(payload.model_key) is None:
        run_and_catalog_benchmarks()
    return trainer.predict(payload.text, model_key=payload.model_key)


@ml_intel_router.get("/predictions/emerging-trends")
def emerging_trend_predictions(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    return predict_emerging_trends(records)


@ml_intel_router.get("/anomalies")
def get_anomalies(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    result = detect_social_anomalies(records)

    db.execute(delete(AnomalyRecord).where(AnomalyRecord.organization_id == org_id))
    for item in result["anomalies"]:
        db.add(
            AnomalyRecord(
                organization_id=org_id,
                anomaly_type=item["anomaly_type"],
                method=item["method"],
                label=item["label"],
                score=item["score"],
                severity=item["severity"],
                details_json=item["details"],
            )
        )
    db.commit()
    return result


@ml_intel_router.get("/spam")
def get_spam_analysis(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    results = analyze_corpus_spam(records)
    db.execute(delete(SpamAnalysis).where(SpamAnalysis.organization_id == org_id))
    for item in results:
        if item["raw_content_id"]:
            db.add(
                SpamAnalysis(
                    organization_id=org_id,
                    raw_content_id=item["raw_content_id"],
                    spam_probability=item["spam_probability"],
                    is_flagged=item["is_flagged"],
                    signals_json=item["signals"],
                )
            )
    db.commit()
    flagged = [r for r in results if r["is_flagged"]]
    return {
        "total_scanned": len(results),
        "flagged_count": len(flagged),
        "items": sorted(results, key=lambda x: x["spam_probability"], reverse=True)[:50],
    }


@ml_intel_router.get("/toxicity")
def get_toxicity_analysis(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    results = []
    db.execute(delete(ToxicityResult).where(ToxicityResult.organization_id == org_id))
    for rec in records:
        res = analyze_toxicity(rec["text"])
        results.append({"raw_content_id": rec["id"], "text_preview": rec["text"][:140], **res})
        db.add(
            ToxicityResult(
                organization_id=org_id,
                raw_content_id=rec["id"],
                toxicity_score=res["toxicity_score"],
                primary_category=res["primary_category"],
                is_flagged=res["is_flagged"],
                matched_signals_json=res["matched_signals"],
            )
        )
    db.commit()
    flagged = [r for r in results if r["is_flagged"]]
    return {
        "total_scanned": len(results),
        "flagged_count": len(flagged),
        "items": sorted(results, key=lambda x: x["toxicity_score"], reverse=True)[:50],
    }


@ml_intel_router.post("/pipeline/run-async")
def run_pipeline_async(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("nlp:run")),
) -> dict[str, Any]:
    """Queue a non-blocking NLP enrichment job in the background runner."""

    def _job() -> dict[str, Any]:
        with SessionLocal() as bg_db:
            return run_nlp_batch_for_org(bg_db, org_id)

    task = job_runner.submit("nlp_batch_enrichment", _job)
    return {"task_id": task.task_id, "status": task.status, "name": task.name}


@ml_intel_router.get("/pipeline/tasks")
def list_pipeline_tasks(
    _: User = Depends(require_permission("sources:read")),
) -> list[dict[str, Any]]:
    return job_runner.list_tasks()
