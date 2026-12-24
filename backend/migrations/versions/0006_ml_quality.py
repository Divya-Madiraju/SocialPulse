"""Create ML models, model evaluations, anomalies, spam analyses, and toxicity results tables.

Revision ID: 0006_ml_quality
Revises: 0005_brand_campaign
Create Date: 2026-12-24
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_ml_quality"
down_revision: str | None = "0005_brand_campaign"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ml_models",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("task_type", sa.String(40), nullable=False, server_default="sentiment"),
        sa.Column("algorithm", sa.String(60), nullable=False),
        sa.Column("active_version", sa.String(32), nullable=False, server_default="1.0.0"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "model_evaluations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("model_id", sa.String(36), sa.ForeignKey("ml_models.id", ondelete="SET NULL"), nullable=True),
        sa.Column("model_name", sa.String(80), nullable=False),
        sa.Column("version", sa.String(32), nullable=False, server_default="1.0.0"),
        sa.Column("dataset_name", sa.String(160), nullable=False),
        sa.Column("accuracy", sa.Float(), nullable=False),
        sa.Column("precision_macro", sa.Float(), nullable=False),
        sa.Column("recall_macro", sa.Float(), nullable=False),
        sa.Column("f1_macro", sa.Float(), nullable=False),
        sa.Column("confusion_matrix_json", sa.JSON(), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("artifact_path", sa.String(255), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "anomaly_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("anomaly_type", sa.String(48), nullable=False),
        sa.Column("method", sa.String(40), nullable=False),
        sa.Column("label", sa.String(180), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(24), nullable=False, server_default="warning"),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "spam_analyses",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("spam_probability", sa.Float(), nullable=False),
        sa.Column("is_flagged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("signals_json", sa.JSON(), nullable=False),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "toxicity_results",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_content_id", sa.String(36), sa.ForeignKey("raw_content.id", ondelete="CASCADE"), nullable=False),
        sa.Column("toxicity_score", sa.Float(), nullable=False),
        sa.Column("primary_category", sa.String(40), nullable=False, server_default="clean"),
        sa.Column("is_flagged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("matched_signals_json", sa.JSON(), nullable=False),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("toxicity_results")
    op.drop_table("spam_analyses")
    op.drop_table("anomaly_records")
    op.drop_table("model_evaluations")
    op.drop_table("ml_models")
