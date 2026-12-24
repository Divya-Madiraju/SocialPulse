"""Executive BI dashboard, custom KPI builder, reports export, data quality, and system health routes."""

from typing import Any

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from analytics.dashboard import build_executive_dashboard, evaluate_custom_kpi
from backend.app.api.deps import require_org_id, require_permission
from backend.app.api.v1.trends import _load_records_with_sentiment
from backend.app.core.cache import cache_client
from backend.app.core.database import get_db
from backend.app.core.exceptions import NotFoundError
from backend.app.models.brand_campaign import CustomKPI, Notification
from backend.app.models.data_ingestion import CollectionJob, DataSource, RawContent
from backend.app.models.identity import User
from backend.app.models.nlp import SentimentResult
from backend.app.models.reports import ReportRecord
from backend.app.models.trends import Topic
from data_engine.validation.quality_monitor import compute_data_quality_metrics
from intelligence.trend_detection.detector import detect_trends
from reporting.generator import build_report_payload, render_report

dashboard_router = APIRouter(prefix="/dashboard", tags=["BI Dashboard"])
kpis_router = APIRouter(prefix="/kpis", tags=["Custom KPIs"])
reports_router = APIRouter(prefix="/reports", tags=["Reporting"])
quality_router = APIRouter(prefix="/quality", tags=["Data Quality"])


class CustomKPICreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    metric_type: str = Field(pattern=r"^(count|positive_pct|negative_pct|avg_score|engagement_sum)$")
    filter_keyword: str | None = None
    filter_source_type: str | None = None
    target_value: float | None = None
    unit: str = ""


class ReportCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    report_type: str = Field(default="executive")
    report_format: str = Field(default="pdf", pattern=r"^(pdf|xlsx|csv|json)$")
    date_from: str | None = None
    date_to: str | None = None


def _enriched_records(db: Session, org_id: str) -> list[dict[str, Any]]:
    rows = db.execute(
        select(RawContent, SentimentResult.label, SentimentResult.score)
        .options(selectinload(RawContent.processed))
        .outerjoin(SentimentResult, SentimentResult.raw_content_id == RawContent.id)
        .where(RawContent.organization_id == org_id, RawContent.is_deleted.is_(False))
        .order_by(RawContent.published_at.asc())
    ).all()
    return [
        {
            "id": raw.id,
            "title": raw.title,
            "text": raw.processed.cleaned_text if raw.processed else raw.original_text,
            "source_type": raw.source_type,
            "source_url": raw.source_url,
            "category": raw.category,
            "region": raw.region,
            "hashtags": raw.processed.hashtags_json if raw.processed else [],
            "language": raw.processed.language if raw.processed else "en",
            "quality_score": raw.processed.quality_score if raw.processed else 1.0,
            "is_spam_candidate": raw.processed.is_spam_candidate if raw.processed else False,
            "is_synthetic": raw.is_synthetic,
            "published_at": raw.published_at.isoformat(),
            "sentiment": lbl or "neutral",
            "sentiment_score": float(sc or 0.0),
            "engagement": (raw.metadata_json or {}).get("engagement", {}),
        }
        for raw, lbl, sc in rows
    ]


@dashboard_router.get("/overview")
def executive_overview(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return executive dashboard KPIs, charts, trends, and alerts strictly from stored records."""
    records = _enriched_records(db, org_id)
    total_sources = int(db.scalar(select(func.count(DataSource.id)).where(DataSource.organization_id == org_id)) or 0)
    active_jobs = int(
        db.scalar(
            select(func.count(CollectionJob.id)).where(
                CollectionJob.organization_id == org_id,
                CollectionJob.status.in_(["pending", "running"]),
            )
        )
        or 0
    )
    total_topics = int(db.scalar(select(func.count(Topic.id)).where(Topic.organization_id == org_id)) or 0)
    unread_alerts = int(
        db.scalar(
            select(func.count(Notification.id)).where(
                Notification.organization_id == org_id,
                Notification.is_read.is_(False),
            )
        )
        or 0
    )
    trends = detect_trends(records, top_k=10)
    data = build_executive_dashboard(
        records=records,
        total_sources=total_sources,
        active_jobs=active_jobs,
        total_topics=total_topics,
        unread_alerts=unread_alerts,
        trends=trends,
    )
    data["cache_backend"] = cache_client.backend_name
    return data


@kpis_router.get("")
def list_custom_kpis(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    records = _enriched_records(db, org_id)
    items = db.scalars(
        select(CustomKPI).where(CustomKPI.organization_id == org_id).order_by(CustomKPI.display_order, CustomKPI.created_at)
    ).all()
    return [
        {
            "id": k.id,
            "name": k.name,
            "metric_type": k.metric_type,
            "filter_keyword": k.filter_keyword,
            "filter_source_type": k.filter_source_type,
            "target_value": k.target_value,
            "unit": k.unit,
            "current_value": evaluate_custom_kpi(
                metric_type=k.metric_type,
                records=records,
                filter_keyword=k.filter_keyword,
                filter_source_type=k.filter_source_type,
            ),
        }
        for k in items
    ]


@kpis_router.post("", status_code=201)
def create_custom_kpi(
    payload: CustomKPICreate,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    kpi = CustomKPI(
        organization_id=org_id,
        name=payload.name,
        metric_type=payload.metric_type,
        filter_keyword=payload.filter_keyword,
        filter_source_type=payload.filter_source_type,
        target_value=payload.target_value,
        unit=payload.unit,
    )
    db.add(kpi)
    db.commit()
    return {"id": kpi.id, "name": kpi.name, "metric_type": kpi.metric_type}


@kpis_router.delete("/{kpi_id}", status_code=204)
def delete_custom_kpi(
    kpi_id: str,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> None:
    kpi = db.scalar(select(CustomKPI).where(CustomKPI.id == kpi_id, CustomKPI.organization_id == org_id))
    if not kpi:
        raise NotFoundError("Custom KPI not found.")
    db.delete(kpi)
    db.commit()


@reports_router.post("", status_code=201)
def create_report(
    payload: ReportCreateRequest,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("reports:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate and persist a report snapshot downloadable as PDF, XLSX, CSV, or JSON."""
    records = _load_records_with_sentiment(db, org_id)
    # Include synthetic flag for accurate notice
    synth_ids = set(
        db.scalars(
            select(RawContent.id).where(RawContent.organization_id == org_id, RawContent.is_synthetic.is_(True))
        ).all()
    )
    for rec in records:
        rec["is_synthetic"] = rec["id"] in synth_ids

    report_payload = build_report_payload(
        title=payload.title,
        report_type=payload.report_type,
        records=records,
        date_from=payload.date_from,
        date_to=payload.date_to,
    )
    rec = ReportRecord(
        organization_id=org_id,
        created_by_user_id=current_user.id,
        title=payload.title,
        report_type=payload.report_type,
        report_format=payload.report_format,
        date_from=payload.date_from,
        date_to=payload.date_to,
        record_count=report_payload["summary_metrics"]["total_records"],
        payload_json=report_payload,
    )
    db.add(rec)
    db.commit()
    return {
        "id": rec.id,
        "title": rec.title,
        "report_type": rec.report_type,
        "report_format": rec.report_format,
        "record_count": rec.record_count,
        "created_at": rec.created_at.isoformat(),
        "summary_metrics": report_payload["summary_metrics"],
        "data_notice": report_payload["data_notice"],
    }


@reports_router.get("")
def list_reports(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("reports:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    items = db.scalars(
        select(ReportRecord)
        .where(ReportRecord.organization_id == org_id)
        .order_by(ReportRecord.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "report_type": r.report_type,
            "report_format": r.report_format,
            "record_count": r.record_count,
            "date_from": r.date_from,
            "date_to": r.date_to,
            "data_notice": (r.payload_json or {}).get("data_notice", ""),
            "created_at": r.created_at.isoformat(),
        }
        for r in items
    ]


@reports_router.get("/{report_id}/download")
def download_report(
    report_id: str,
    fmt: str | None = None,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("reports:read")),
    db: Session = Depends(get_db),
) -> Response:
    """Download a persisted report as PDF, XLSX, CSV, or JSON."""
    rec = db.scalar(select(ReportRecord).where(ReportRecord.id == report_id, ReportRecord.organization_id == org_id))
    if not rec:
        raise NotFoundError("Report not found.")
    target_fmt = fmt or rec.report_format or "pdf"
    content_bytes, media_type, ext = render_report(rec.payload_json, target_fmt)
    safe_title = "".join(c if c.isalnum() or c in "-_" else "_" for c in rec.title)[:50] or "report"
    return Response(
        content=content_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.{ext}"'},
    )


@quality_router.get("/overview")
def quality_overview(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("sources:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _enriched_records(db, org_id)
    jobs = db.scalars(select(CollectionJob).where(CollectionJob.organization_id == org_id)).all()
    failed = sum(1 for j in jobs if j.status == "failed")
    dups = sum(j.records_duplicates for j in jobs)
    return compute_data_quality_metrics(
        raw_records=records,
        total_jobs=len(jobs),
        failed_jobs=failed,
        total_duplicates_caught=dups,
    )
