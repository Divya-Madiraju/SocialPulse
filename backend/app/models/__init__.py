"""SocialPulse SQLAlchemy ORM models registry."""

from backend.app.core.database import Base
from backend.app.models.brand_campaign import (
    AlertRule,
    BrandProfile,
    Campaign,
    CompetitorProfile,
    CustomKPI,
    Notification,
)
from backend.app.models.data_ingestion import (
    CollectionJob,
    ConnectorConfig,
    ContentMetadata,
    DataRetentionPolicy,
    DataSource,
    ImportHistory,
    ProcessedContent,
    RawContent,
)
from backend.app.models.identity import (
    AuditLog,
    Organization,
    Permission,
    RefreshToken,
    Role,
    RolePermission,
    User,
)
from backend.app.models.ml_quality import (
    AnomalyRecord,
    MLModelRecord,
    ModelEvaluation,
    SpamAnalysis,
    ToxicityResult,
)
from backend.app.models.nlp import (
    AspectSentiment,
    DiscussionSummary,
    EmotionResult,
    HashtagRecord,
    KeywordRecord,
    NamedEntity,
    SentimentResult,
)
from backend.app.models.reports import ReportRecord
from backend.app.models.trends import (
    Topic,
    TopicAssignment,
    TopicEvolutionEvent,
    TrendRecord,
    ViralEvent,
)

__all__ = [
    "AlertRule",
    "AnomalyRecord",
    "AspectSentiment",
    "AuditLog",
    "Base",
    "BrandProfile",
    "Campaign",
    "CollectionJob",
    "CompetitorProfile",
    "ConnectorConfig",
    "ContentMetadata",
    "CustomKPI",
    "DataRetentionPolicy",
    "DataSource",
    "DiscussionSummary",
    "EmotionResult",
    "HashtagRecord",
    "ImportHistory",
    "KeywordRecord",
    "MLModelRecord",
    "ModelEvaluation",
    "NamedEntity",
    "Notification",
    "Organization",
    "Permission",
    "ProcessedContent",
    "RawContent",
    "RefreshToken",
    "ReportRecord",
    "Role",
    "RolePermission",
    "SentimentResult",
    "SpamAnalysis",
    "Topic",
    "TopicAssignment",
    "TopicEvolutionEvent",
    "ToxicityResult",
    "TrendRecord",
    "User",
    "ViralEvent",
]
