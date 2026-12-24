"""ML model registry, versions, evaluations, anomalies, spam, and toxicity ORM models."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.database import Base
from backend.app.models.base import TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class MLModelRecord(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Registered ML model entry supporting versioning and evaluation history."""

    __tablename__ = "ml_models"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    task_type: Mapped[str] = mapped_column(String(40), nullable=False, default="sentiment")
    algorithm: Mapped[str] = mapped_column(String(60), nullable=False)
    active_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ModelEvaluation(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Persisted benchmark evaluation run for a model version."""

    __tablename__ = "model_evaluations"

    model_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("ml_models.id", ondelete="SET NULL"), nullable=True
    )
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(160), nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    precision_macro: Mapped[float] = mapped_column(Float, nullable=False)
    recall_macro: Mapped[float] = mapped_column(Float, nullable=False)
    f1_macro: Mapped[float] = mapped_column(Float, nullable=False)
    confusion_matrix_json: Mapped[list[list[int]]] = mapped_column(JSON, default=list, nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    artifact_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AnomalyRecord(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Detected statistical or Isolation Forest anomaly event."""

    __tablename__ = "anomaly_records"

    anomaly_type: Mapped[str] = mapped_column(String(48), nullable=False)  # volume_spike/sentiment_shift/engagement_outlier
    method: Mapped[str] = mapped_column(String(40), nullable=False)  # z_score/isolation_forest
    label: Mapped[str] = mapped_column(String(180), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="warning", nullable=False)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class SpamAnalysis(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Spam and suspicious repetitive pattern analysis record."""

    __tablename__ = "spam_analyses"

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    spam_probability: Mapped[float] = mapped_column(Float, nullable=False)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    signals_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class ToxicityResult(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Explainable toxicity/abuse/harassment indicator result."""

    __tablename__ = "toxicity_results"

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    toxicity_score: Mapped[float] = mapped_column(Float, nullable=False)
    primary_category: Mapped[str] = mapped_column(String(40), default="clean", nullable=False)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    matched_signals_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
