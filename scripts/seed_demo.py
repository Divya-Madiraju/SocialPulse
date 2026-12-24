"""Idempotent demo workspace seeder loading clearly labeled SYNTHETIC sample data."""

from pathlib import Path

from sqlalchemy import select

from backend.app.api.v1.nlp import run_nlp_batch_for_org
from backend.app.core.database import SessionLocal, init_db
from backend.app.core.security import hash_password
from backend.app.models.brand_campaign import (
    AlertRule,
    BrandProfile,
    Campaign,
    CompetitorProfile,
    CustomKPI,
)
from backend.app.models.data_ingestion import DataSource
from backend.app.models.identity import Organization
from backend.app.repositories.identity import IdentityRepository
from data_engine.connectors.file_connectors import CsvDatasetConnector
from data_engine.pipelines.orchestrator import IngestionPipeline

DEMO_EMAIL = "demo@socialpulse.io"
DEMO_PASSWORD = "DemoPassword123!"


def seed_demo() -> None:
    init_db()
    with SessionLocal() as db:
        repo = IdentityRepository(db)
        repo.ensure_default_roles()

        user = repo.get_user_by_email(DEMO_EMAIL)
        if not user:
            org = repo.get_org_by_slug("socialpulse-demo-sandbox")
            if not org:
                org = repo.create_org(
                    name="SocialPulse Demo Sandbox (Synthetic)",
                    slug="socialpulse-demo-sandbox",
                    industry="Analytics & SaaS",
                )
            role = repo.get_role_by_name("org_admin")
            assert role is not None
            user = repo.create_user(
                email=DEMO_EMAIL,
                full_name="Demo Analyst",
                password_hash=hash_password(DEMO_PASSWORD),
                role_id=role.id,
                organization_id=org.id,
                is_verified=True,
            )
            db.commit()
        else:
            org = db.get(Organization, user.organization_id)
            assert org is not None

        source = db.scalar(
            select(DataSource).where(
                DataSource.organization_id == org.id,
                DataSource.name == "Synthetic Multi-Source Sample",
            )
        )
        if not source:
            source = DataSource(
                organization_id=org.id,
                name="Synthetic Multi-Source Sample",
                source_type="synthetic_sandbox",
                description="Explicitly synthetic dataset for local product demonstration (not live social data).",
                is_synthetic=True,
                attribution_note="SYNTHETIC sample dataset — not live social media activity.",
            )
            db.add(source)
            db.commit()

        csv_bytes = Path("datasets/synthetic_social_posts.csv").read_bytes()
        records = CsvDatasetConnector(csv_bytes, is_synthetic=True).collect()
        IngestionPipeline(db).ingest_records(
            organization_id=org.id,
            source=source,
            records=records,
            job_type="seed_synthetic",
            force_synthetic=True,
        )
        run_nlp_batch_for_org(db, org.id, target_terms=["NovaCloud", "PulsePro", "EcoBrew", "SkyMetric", "AeroPhone"])

        if not db.scalar(select(BrandProfile).where(BrandProfile.organization_id == org.id)):
            db.add(BrandProfile(organization_id=org.id, name="NovaCloud", keywords_json=["NovaCloud"], hashtags_json=["novacloud"], negative_alert_threshold_pct=30))
            db.add(CompetitorProfile(organization_id=org.id, name="PulsePro", keywords_json=["PulsePro"], hashtags_json=["pulsepro"]))
            db.add(CompetitorProfile(organization_id=org.id, name="SkyMetric", keywords_json=["SkyMetric"], hashtags_json=["skymetric"]))
            db.add(Campaign(organization_id=org.id, name="WinterPulse26 Launch", objective="Drive Q4 analytics adoption", keywords_json=["WinterPulse26"], hashtags_json=["winterpulse26"], budget_usd=5000))
            db.add(AlertRule(organization_id=org.id, name="Negative Pricing Spike", rule_type="negative_spike", keywords_json=["pricing", "refund", "outage"], threshold_value=35, severity="warning"))
            db.add(CustomKPI(organization_id=org.id, name="NovaCloud Positive Share", metric_type="positive_pct", filter_keyword="NovaCloud", target_value=65, unit="%"))
            db.commit()

    print(f"Seeded demo sandbox successfully. Login: {DEMO_EMAIL} / {DEMO_PASSWORD}")


if __name__ == "__main__":
    seed_demo()
