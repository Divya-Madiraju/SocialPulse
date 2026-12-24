"""Data source, connector, collection job, raw/processed content, and retention ORM models."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.core.database import Base
from backend.app.models.base import (
    SoftDeleteMixin,
    TenantMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    utc_now,
)


class DataSource(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Registered public data source or upload dataset source."""

    __tablename__ = "data_sources"
    __table_args__ = (UniqueConstraint("organization_id", "name", name="uq_source_org_name"),)

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    schedule_cron: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rate_limit_per_min: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    attribution_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    connector_config: Mapped["ConnectorConfig | None"] = relationship(
        back_populates="source", uselist=False, cascade="all, delete-orphan"
    )
    jobs: Mapped[list["CollectionJob"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class ConnectorConfig(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Encrypted connector configuration linked to a data source."""

    __tablename__ = "connector_configs"

    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("data_sources.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    endpoint_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    query_params_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    encrypted_credentials: Mapped[str | None] = mapped_column(Text, nullable=True)
    pagination_limit: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    retry_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)

    source: Mapped[DataSource] = relationship(back_populates="connector_config")


class CollectionJob(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Ingestion or pipeline execution job record with status and error logs."""

    __tablename__ = "collection_jobs"
    __table_args__ = (Index("ix_jobs_org_status", "organization_id", "status"),)

    source_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("data_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    job_type: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    records_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_accepted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_duplicates: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    records_rejected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    logs_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    source: Mapped[DataSource | None] = relationship(back_populates="jobs")


class ImportHistory(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Audit trail for uploaded CSV, JSON, or manually imported datasets."""

    __tablename__ = "import_history"

    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("collection_jobs.id", ondelete="SET NULL"), nullable=True
    )
    uploaded_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class RawContent(Base, UUIDPrimaryKeyMixin, TenantMixin, SoftDeleteMixin):
    """Immutable original public text record with source attribution and content hash."""

    __tablename__ = "raw_content"
    __table_args__ = (
        Index("ix_raw_org_published", "organization_id", "published_at"),
        Index("ix_raw_org_hash", "organization_id", "content_hash"),
    )

    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("collection_jobs.id", ondelete="SET NULL"), nullable=True
    )
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    author_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    region: Mapped[str | None] = mapped_column(String(80), nullable=True)
    category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    processed: Mapped["ProcessedContent | None"] = relationship(
        back_populates="raw_content", uselist=False, cascade="all, delete-orphan"
    )
    extra_metadata: Mapped["ContentMetadata | None"] = relationship(
        back_populates="raw_content", uselist=False, cascade="all, delete-orphan"
    )


class ProcessedContent(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Normalized, tokenized, and language-tagged representation of RawContent."""

    __tablename__ = "processed_content"

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_text: Mapped[str] = mapped_column(Text, nullable=False)
    tokens_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    hashtags_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    mentions_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    emojis_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    urls_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en", nullable=False, index=True)
    language_confidence: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_spam_candidate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    raw_content: Mapped[RawContent] = relationship(back_populates="processed")


class ContentMetadata(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Extended attribution and data-lineage metadata for a RawContent record."""

    __tablename__ = "content_metadata"

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    platform_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    channel_or_forum: Mapped[str | None] = mapped_column(String(160), nullable=True)
    attribution_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pipeline_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    lineage_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    raw_content: Mapped[RawContent] = relationship(back_populates="extra_metadata")


class DataRetentionPolicy(Base, UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin):
    """Organization data retention and automated purge configuration."""

    __tablename__ = "data_retention_policies"

    source_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    retain_days: Mapped[int] = mapped_column(Integer, default=365, nullable=False)
    anonymize_authors: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_purge_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
