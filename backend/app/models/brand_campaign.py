"""Brand monitoring, competitor intelligence, campaign analytics, engagement, alert, and notification models."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.database import Base
from backend.app.models.base import TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin, utc_now


class BrandProfile(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Monitored brand configuration supporting multiple brands per organization."""

    __tablename__ = "brand_profiles"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    hashtags_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    negative_alert_threshold_pct: Mapped[float] = mapped_column(Float, default=35.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CompetitorProfile(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Registered competitor profile for Share of Voice and topic benchmarking."""

    __tablename__ = "competitor_profiles"

    brand_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("brand_profiles.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    hashtags_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Campaign(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Marketing campaign tracking workspace."""

    __tablename__ = "campaigns"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    objective: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    hashtags_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    budget_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)


class AlertRule(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Configurable keyword, crisis, or negative sentiment alert rule."""

    __tablename__ = "alert_rules"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(40), nullable=False)  # keyword/negative_spike/crisis/volume
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, default=30.0, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="warning", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Notification(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Generated alert notification or system message."""

    __tablename__ = "notifications"

    rule_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("alert_rules.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="info", nullable=False)
    category: Mapped[str] = mapped_column(String(40), default="alert", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class CustomKPI(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """User-defined custom KPI formula configuration for the BI workspace."""

    __tablename__ = "custom_kpis"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    metric_type: Mapped[str] = mapped_column(String(40), nullable=False)  # count/positive_pct/negative_pct/avg_score/engagement_sum
    filter_keyword: Mapped[str | None] = mapped_column(String(120), nullable=True)
    filter_source_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    target_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(24), default="", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
