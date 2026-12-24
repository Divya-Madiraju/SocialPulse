"""Create NLP tables for sentiment, aspect sentiment, emotions, keywords, hashtags, entities, summaries.

Revision ID: 0003_nlp
Revises: 0002_data_ingestion
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_nlp"
down_revision: str | None = "0002_data_ingestion"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sentiment_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("model_name", sa.String(80), nullable=False),
        sa.Column("label", sa.String(16), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("sentence_scores_json", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_sentiment_org_label", "sentiment_results", ["organization_id", "label"])

    op.create_table(
        "aspect_sentiments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("aspect", sa.String(100), nullable=False),
        sa.Column("label", sa.String(16), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("evidence_snippet", sa.Text(), nullable=True),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "emotion_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("primary_emotion", sa.String(32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("scores_json", sa.JSON(), nullable=False),
        sa.Column("model_name", sa.String(80), nullable=False),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "keyword_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("term", sa.String(120), nullable=False),
        sa.Column("relevance_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("frequency", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("sentiment_label", sa.String(16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_keyword_org_term", "keyword_records", ["organization_id", "term"])

    op.create_table(
        "hashtag_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tag", sa.String(100), nullable=False),
        sa.Column("sentiment_label", sa.String(16), nullable=True),
        sa.Column("sentiment_score", sa.Float(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_hashtag_org_tag", "hashtag_records", ["organization_id", "tag"])

    op.create_table(
        "named_entities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("text", sa.String(160), nullable=False),
        sa.Column("entity_type", sa.String(32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("sentiment_label", sa.String(16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_entity_org_type_text", "named_entities", ["organization_id", "entity_type", "text"])

    op.create_table(
        "discussion_summaries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope_type", sa.String(40), nullable=False),
        sa.Column("scope_key", sa.String(160), nullable=True),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("positive_highlights_json", sa.JSON(), nullable=False),
        sa.Column("negative_highlights_json", sa.JSON(), nullable=False),
        sa.Column("key_themes_json", sa.JSON(), nullable=False),
        sa.Column("source_record_ids_json", sa.JSON(), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("discussion_summaries")
    op.drop_table("named_entities")
    op.drop_table("hashtag_records")
    op.drop_table("keyword_records")
    op.drop_table("emotion_results")
    op.drop_table("aspect_sentiments")
    op.drop_table("sentiment_results")
