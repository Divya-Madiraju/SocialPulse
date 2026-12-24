"""Shared domain enumerations and constants."""

from enum import StrEnum


class RoleName(StrEnum):
    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"
    ANALYST = "analyst"
    BRAND_MANAGER = "brand_manager"
    RESEARCHER = "researcher"
    VIEWER = "viewer"


class SentimentLabel(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class EmotionLabel(StrEnum):
    HAPPINESS = "happiness"
    ANGER = "anger"
    SADNESS = "sadness"
    FEAR = "fear"
    SURPRISE = "surprise"
    DISGUST = "disgust"
    EXCITEMENT = "excitement"
    FRUSTRATION = "frustration"
    TRUST = "trust"
    ANTICIPATION = "anticipation"


class SourceType(StrEnum):
    CSV = "csv"
    JSON = "json"
    MANUAL = "manual"
    RSS = "rss"
    NEWS = "news"
    REDDIT = "reddit"
    YOUTUBE = "youtube"
    FORUM = "forum"
    REVIEWS = "reviews"
    SYNTHETIC_SANDBOX = "synthetic_sandbox"


class JobStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"
    CANCELLED = "cancelled"


class TrendStatus(StrEnum):
    EMERGING = "emerging"
    GROWING = "growing"
    POPULAR = "popular"
    DECLINING = "declining"
    SPIKING = "spiking"


class ReportFormat(StrEnum):
    PDF = "pdf"
    XLSX = "xlsx"
    CSV = "csv"
    JSON = "json"


class ReportType(StrEnum):
    EXECUTIVE = "executive"
    SENTIMENT = "sentiment"
    TRENDS = "trends"
    BRAND = "brand"
    COMPETITOR = "competitor"
    HASHTAG = "hashtag"
    KEYWORD = "keyword"
    ENGAGEMENT = "engagement"
    CAMPAIGN = "campaign"


DEFAULT_PERMISSIONS: dict[RoleName, list[str]] = {
    RoleName.SUPER_ADMIN: ["*"],
    RoleName.ORG_ADMIN: [
        "org:read",
        "org:write",
        "users:read",
        "users:write",
        "sources:read",
        "sources:write",
        "content:read",
        "content:write",
        "analytics:read",
        "nlp:run",
        "brands:write",
        "campaigns:write",
        "reports:read",
        "reports:write",
        "models:write",
        "audit:read",
        "retention:write",
    ],
    RoleName.ANALYST: [
        "org:read",
        "sources:read",
        "sources:write",
        "content:read",
        "content:write",
        "analytics:read",
        "nlp:run",
        "brands:write",
        "campaigns:write",
        "reports:read",
        "reports:write",
        "models:write",
    ],
    RoleName.BRAND_MANAGER: [
        "org:read",
        "sources:read",
        "content:read",
        "analytics:read",
        "brands:write",
        "campaigns:write",
        "reports:read",
        "reports:write",
    ],
    RoleName.RESEARCHER: [
        "org:read",
        "sources:read",
        "content:read",
        "analytics:read",
        "nlp:run",
        "reports:read",
        "reports:write",
    ],
    RoleName.VIEWER: [
        "org:read",
        "content:read",
        "analytics:read",
        "reports:read",
    ],
}
