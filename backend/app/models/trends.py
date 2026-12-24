"""Topic modeling, trend record, topic evolution, hashtag metric, and viral event ORM models."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.database import Base
from backend.app.models.base import TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class Topic(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Automatically discovered (and analyst-renameable) topic cluster."""

    __tablename__ = "topics"

    label: Mapped[str] = mapped_column(String(160), nullable=False)
    auto_label: Mapped[str] = mapped_column(String(160), nullable=False)
    method: Mapped[str] = mapped_column(String(40), nullable=False, default="nmf")
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    coherence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_sentiment_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_renamed_by_analyst: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class TopicAssignment(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Assignment of a content record to a topic with membership weight."""

    __tablename__ = "topic_assignments"
    __table_args__ = (Index("ix_topic_assign_topic", "topic_id"),)

    topic_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("topics.id", ondelete="CASCADE"), nullable=False
    )
    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class TrendRecord(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Detected trend item distinguishing popularity from growth velocity."""

    __tablename__ = "trend_records"
    __table_args__ = (Index("ix_trend_org_status", "organization_id", "status"),)

    term: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    term_type: Mapped[str] = mapped_column(String(32), nullable=False, default="keyword")  # keyword/hashtag/topic
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # emerging/growing/popular/declining/spiking
    mention_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    growth_rate_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    source_diversity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    popularity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    trend_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    z_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_sentiment_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class TopicEvolutionEvent(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Tracks newly appearing, persistent, merging, splitting, or declining topics."""

    __tablename__ = "topic_evolution_events"

    topic_label: Mapped[str] = mapped_column(String(160), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)  # new/persistent/merging/splitting/declining
    window_label: Mapped[str] = mapped_column(String(64), nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    related_topics_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class ViralEvent(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """High-velocity discussion or content propagation anomaly."""

    __tablename__ = "viral_events"

    raw_content_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(180), nullable=False)
    viral_score: Mapped[float] = mapped_column(Float, nullable=False)
    growth_multiplier: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    engagement_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    indicators_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
