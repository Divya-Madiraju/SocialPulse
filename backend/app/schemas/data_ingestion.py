"""Pydantic schemas for data sources, connectors, imports, jobs, content explorer, and retention."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DataSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    source_type: str = Field(min_length=2, max_length=40)
    description: str | None = None
    is_synthetic: bool = False
    schedule_cron: str | None = Field(default=None, max_length=64)
    rate_limit_per_min: int = Field(default=30, ge=1, le=600)
    attribution_note: str | None = Field(default=None, max_length=255)
    endpoint_url: str | None = Field(default=None, max_length=512)
    query_params_json: dict[str, Any] = Field(default_factory=dict)
    credentials: dict[str, Any] | None = None


class DataSourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = None
    is_active: bool | None = None
    schedule_cron: str | None = None
    rate_limit_per_min: int | None = Field(default=None, ge=1, le=600)
    attribution_note: str | None = None


class DataSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    source_type: str
    description: str | None
    is_synthetic: bool
    is_active: bool
    schedule_cron: str | None
    rate_limit_per_min: int
    attribution_note: str | None
    last_collected_at: datetime | None
    created_at: datetime


class ManualImportRequest(BaseModel):
    source_id: str | None = None
    source_name: str = "Manual Text Import"
    texts: list[str] = Field(min_length=1, max_length=1000)
    category: str | None = None
    is_synthetic: bool = False


class CollectionJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_id: str | None
    job_type: str
    status: str
    records_received: int
    records_accepted: int
    records_duplicates: int
    records_rejected: int
    error_message: str | None
    logs_json: list[dict[str, Any]]
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ImportHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_id: str
    job_id: str | None
    filename: str
    file_format: str
    file_size_bytes: int
    checksum_sha256: str
    is_synthetic: bool
    created_at: datetime


class ContentItemOut(BaseModel):
    id: str
    source_id: str
    source_type: str
    source_url: str | None
    title: str | None
    original_text: str
    cleaned_text: str | None = None
    normalized_text: str | None = None
    hashtags: list[str] = Field(default_factory=list)
    mentions: list[str] = Field(default_factory=list)
    language: str | None = None
    quality_score: float | None = None
    is_spam_candidate: bool = False
    is_synthetic: bool = False
    category: str | None = None
    region: str | None = None
    sentiment: str | None = None
    sentiment_confidence: float | None = None
    emotion: str | None = None
    engagement: dict[str, int | None] = Field(default_factory=dict)
    published_at: datetime
    collected_at: datetime


class RetentionPolicyCreate(BaseModel):
    source_type: str | None = None
    retain_days: int = Field(default=365, ge=7, le=3650)
    anonymize_authors: bool = True
    auto_purge_enabled: bool = False


class RetentionPolicyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_type: str | None
    retain_days: int
    anonymize_authors: bool
    auto_purge_enabled: bool
    last_executed_at: datetime | None
    created_at: datetime
