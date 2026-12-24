"""Create topics, topic assignments, trend records, evolution events, and viral events tables.

Revision ID: 0004_trends
Revises: 0003_nlp
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_trends"
down_revision: str | None = "0003_nlp"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "topics",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(160), nullable=False),
        sa.Column("auto_label", sa.String(160), nullable=False),
        sa.Column("method", sa.String(40), nullable=False, server_default="nmf"),
        sa.Column("keywords_json", sa.JSON(), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("coherence_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("avg_sentiment_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_renamed_by_analyst", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "topic_assignments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_id", sa.String(36), sa.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False, server_default="1"),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_topic_assign_topic", "topic_assignments", ["topic_id"])

    op.create_table(
        "trend_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("term", sa.String(160), nullable=False),
        sa.Column("term_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("mention_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("growth_rate_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("source_diversity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("popularity_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("trend_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("z_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("avg_sentiment_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_trend_org_status", "trend_records", ["organization_id", "status"])

    op.create_table(
        "topic_evolution_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_label", sa.String(160), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("window_label", sa.String(64), nullable=False),
        sa.Column("similarity_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("related_topics_json", sa.JSON(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "viral_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="SET NULL"), nullable=True),
        sa.Column("label", sa.String(180), nullable=False),
        sa.Column("viral_score", sa.Float(), nullable=False),
        sa.Column("growth_multiplier", sa.Float(), nullable=False, server_default="1"),
        sa.Column("engagement_total", sa.Integer(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("indicators_json", sa.JSON(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("viral_events")
    op.drop_table("topic_evolution_events")
    op.drop_table("trend_records")
    op.drop_table("topic_assignments")
    op.drop_table("topics")
