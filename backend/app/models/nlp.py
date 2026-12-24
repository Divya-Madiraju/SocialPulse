"""NLP analysis ORM models: sentiment, aspect sentiment, emotions, keywords, hashtags, entities, summaries."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.core.database import Base
from backend.app.models.base import TenantMixin, UUIDPrimaryKeyMixin, utc_now


class SentimentResult(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Document-level and sentence-level sentiment classification."""

    __tablename__ = "sentiment_results"
    __table_args__ = (Index("ix_sentiment_org_label", "organization_id", "label"),)

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(String(80), nullable=False, default="lexicon_v1")
    label: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    score: Mapped[float] = mapped_column(Float, nullable=False)  # -1.0 to +1.0
    confidence: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 to 1.0
    sentence_scores_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AspectSentiment(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Aspect, product, brand, or topic-specific sentiment score."""

    __tablename__ = "aspect_sentiments"

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    aspect: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class EmotionResult(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Multi-emotion classification scores across 10 emotions."""

    __tablename__ = "emotion_results"

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    primary_emotion: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    scores_json: Mapped[dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), default="emotion_lexicon_v1", nullable=False)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class KeywordRecord(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Extracted keyword or phrase with relevance score linked to a record."""

    __tablename__ = "keyword_records"
    __table_args__ = (Index("ix_keyword_org_term", "organization_id", "term"),)

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    term: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    frequency: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    sentiment_label: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class HashtagRecord(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Normalized hashtag occurrences with associated sentiment."""

    __tablename__ = "hashtag_records"
    __table_args__ = (Index("ix_hashtag_org_tag", "organization_id", "tag"),)

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tag: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sentiment_label: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class NamedEntity(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Context-aware named entity extracted from public text."""

    __tablename__ = "named_entities"
    __table_args__ = (Index("ix_entity_org_type_text", "organization_id", "entity_type", "text"),)

    raw_content_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False, index=True
    )
    text: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    sentiment_label: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class DiscussionSummary(Base, UUIDPrimaryKeyMixin, TenantMixin):
    """Traceable extractive summary of collected public discussions."""

    __tablename__ = "discussion_summaries"

    scope_type: Mapped[str] = mapped_column(String(40), nullable=False, default="overall")
    scope_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    positive_highlights_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    negative_highlights_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    key_themes_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    source_record_ids_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
