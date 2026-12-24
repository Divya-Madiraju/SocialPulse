"""SocialPulse SQLAlchemy ORM models registry."""

from backend.app.core.database import Base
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
from backend.app.models.nlp import (
    AspectSentiment,
    DiscussionSummary,
    EmotionResult,
    HashtagRecord,
    KeywordRecord,
    NamedEntity,
    SentimentResult,
)
from backend.app.models.trends import (
    Topic,
    TopicAssignment,
    TopicEvolutionEvent,
    TrendRecord,
    ViralEvent,
)

__all__ = [
    "AspectSentiment",
    "AuditLog",
    "Base",
    "CollectionJob",
    "ConnectorConfig",
    "ContentMetadata",
    "DataRetentionPolicy",
    "DataSource",
    "DiscussionSummary",
    "EmotionResult",
    "HashtagRecord",
    "ImportHistory",
    "KeywordRecord",
    "NamedEntity",
    "Organization",
    "Permission",
    "ProcessedContent",
    "RawContent",
    "RefreshToken",
    "Role",
    "RolePermission",
    "SentimentResult",
    "Topic",
    "TopicAssignment",
    "TopicEvolutionEvent",
    "TrendRecord",
    "User",
    "ViralEvent",
]
