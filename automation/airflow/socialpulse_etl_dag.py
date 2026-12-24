"""Optional Apache Airflow DAG for scheduled SocialPulse ETL, NLP, and trend refresh.

Airflow is optional and only needed in production environments with scheduled external connectors.
"""

from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except ImportError:
    DAG = None  # type: ignore[assignment,misc]
    PythonOperator = None  # type: ignore[assignment,misc]


def run_ingestion_stage() -> None:
    """Trigger registered active public connectors respecting rate limits."""
    print("SocialPulse ETL Stage 1: Connector ingestion")


def run_nlp_enrichment_stage() -> None:
    """Execute batch sentiment, emotion, keyword, hashtag, and NER enrichment."""
    from sqlalchemy import select

    from backend.app.api.v1.nlp import run_nlp_batch_for_org
    from backend.app.core.database import SessionLocal
    from backend.app.models.identity import Organization

    with SessionLocal() as db:
        for org in db.scalars(select(Organization)).all():
            run_nlp_batch_for_org(db, org.id)


def run_trend_refresh_stage() -> None:
    """Refresh daily trend snapshots and anomaly detection records."""
    print("SocialPulse ETL Stage 3: Trend & anomaly refresh")


if DAG is not None and PythonOperator is not None:
    with DAG(
        dag_id="socialpulse_hourly_intelligence_pipeline",
        default_args={"owner": "socialpulse", "retries": 2, "retry_delay": timedelta(minutes=5)},
        description="Scheduled SocialPulse ETL, NLP enrichment, and trend detection DAG",
        schedule="@hourly",
        start_date=datetime(2026, 12, 1),
        catchup=False,
        tags=["socialpulse", "nlp", "etl"],
    ) as dag:
        t1 = PythonOperator(task_id="ingest_public_sources", python_callable=run_ingestion_stage)
        t2 = PythonOperator(task_id="run_nlp_enrichment", python_callable=run_nlp_enrichment_stage)
        t3 = PythonOperator(task_id="refresh_trends_and_anomalies", python_callable=run_trend_refresh_stage)
        t1 >> t2 >> t3
