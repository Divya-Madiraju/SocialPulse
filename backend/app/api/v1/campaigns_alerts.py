"""Campaign analytics, engagement, audience interest, alert rules, and notifications endpoints."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from analytics.audience import analyze_audience_interests
from analytics.campaigns import evaluate_campaign
from analytics.engagement import analyze_engagement
from automation.alerts import evaluate_alert_rule
from backend.app.api.deps import require_org_id, require_permission
from backend.app.api.v1.trends import _load_records_with_sentiment
from backend.app.core.database import get_db
from backend.app.core.exceptions import NotFoundError
from backend.app.models.brand_campaign import AlertRule, Campaign, Notification
from backend.app.models.identity import User

campaigns_router = APIRouter(prefix="/campaigns", tags=["Campaign Analytics"])
engagement_router = APIRouter(prefix="/engagement", tags=["Engagement Analytics"])
audience_router = APIRouter(prefix="/audience", tags=["Audience Interests"])
alerts_router = APIRouter(prefix="/alerts", tags=["Alerts & Notifications"])


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    objective: str | None = None
    keywords: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    start_date: datetime | None = None
    end_date: datetime | None = None
    budget_usd: float | None = Field(default=None, ge=0)
    status: str = "active"


class AlertRuleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    rule_type: str = Field(pattern=r"^(keyword|negative_spike|crisis|volume)$")
    keywords: list[str] = Field(default_factory=list)
    threshold_value: float = Field(default=30.0, ge=0)
    severity: str = Field(default="warning", pattern=r"^(info|warning|critical)$")


@campaigns_router.get("")
def list_campaigns(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    records = _load_records_with_sentiment(db, org_id)
    campaigns = db.scalars(
        select(Campaign).where(Campaign.organization_id == org_id).order_by(Campaign.created_at.desc())
    ).all()
    results = []
    for c in campaigns:
        metrics = evaluate_campaign(
            campaign_id=c.id,
            name=c.name,
            keywords=c.keywords_json or [c.name],
            hashtags=c.hashtags_json or [],
            records=records,
            total_org_records=len(records),
            budget_usd=c.budget_usd,
        )
        results.append(
            {
                "id": c.id,
                "name": c.name,
                "objective": c.objective,
                "keywords": c.keywords_json,
                "hashtags": c.hashtags_json,
                "status": c.status,
                "budget_usd": c.budget_usd,
                "start_date": c.start_date.isoformat() if c.start_date else None,
                "end_date": c.end_date.isoformat() if c.end_date else None,
                "metrics": metrics,
            }
        )
    return results


@campaigns_router.post("", status_code=201)
def create_campaign(
    payload: CampaignCreate,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("campaigns:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    camp = Campaign(
        organization_id=org_id,
        name=payload.name,
        objective=payload.objective,
        keywords_json=payload.keywords or [payload.name],
        hashtags_json=[h.lstrip("#").lower() for h in payload.hashtags],
        start_date=payload.start_date,
        end_date=payload.end_date,
        budget_usd=payload.budget_usd,
        status=payload.status,
    )
    db.add(camp)
    db.commit()
    return {"id": camp.id, "name": camp.name, "status": camp.status}


@campaigns_router.delete("/{campaign_id}", status_code=204)
def delete_campaign(
    campaign_id: str,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("campaigns:write")),
    db: Session = Depends(get_db),
) -> None:
    camp = db.scalar(select(Campaign).where(Campaign.id == campaign_id, Campaign.organization_id == org_id))
    if not camp:
        raise NotFoundError("Campaign not found.")
    db.delete(camp)
    db.commit()


@engagement_router.get("/overview")
def engagement_overview(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    return analyze_engagement(records)


@audience_router.get("/interests")
def audience_interests(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    return analyze_audience_interests(records)


@alerts_router.get("/rules")
def list_alert_rules(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rules = db.scalars(select(AlertRule).where(AlertRule.organization_id == org_id)).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "rule_type": r.rule_type,
            "keywords": r.keywords_json,
            "threshold_value": r.threshold_value,
            "severity": r.severity,
            "is_active": r.is_active,
        }
        for r in rules
    ]


@alerts_router.post("/rules", status_code=201)
def create_alert_rule(
    payload: AlertRuleCreate,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("brands:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rule = AlertRule(
        organization_id=org_id,
        name=payload.name,
        rule_type=payload.rule_type,
        keywords_json=payload.keywords,
        threshold_value=payload.threshold_value,
        severity=payload.severity,
    )
    db.add(rule)
    db.commit()
    return {"id": rule.id, "name": rule.name, "rule_type": rule.rule_type}


@alerts_router.post("/evaluate")
def evaluate_all_rules(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    rules = db.scalars(
        select(AlertRule).where(AlertRule.organization_id == org_id, AlertRule.is_active.is_(True))
    ).all()
    triggered = []
    for rule in rules:
        alert = evaluate_alert_rule(
            rule_name=rule.name,
            rule_type=rule.rule_type,
            keywords=rule.keywords_json,
            threshold_value=rule.threshold_value,
            severity=rule.severity,
            records=records,
        )
        if alert:
            notif = Notification(
                organization_id=org_id,
                rule_id=rule.id,
                title=alert["title"],
                message=alert["message"],
                severity=alert["severity"],
                category=alert["category"],
                metadata_json=alert["metadata"],
            )
            db.add(notif)
            triggered.append(alert)
    db.commit()
    return {"evaluated_rules": len(rules), "triggered_count": len(triggered), "alerts": triggered}


@alerts_router.get("/notifications")
def list_notifications(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    items = db.scalars(
        select(Notification)
        .where(Notification.organization_id == org_id)
        .order_by(Notification.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "category": n.category,
            "is_read": n.is_read,
            "metadata": n.metadata_json,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]


@alerts_router.post("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: str,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    notif = db.scalar(
        select(Notification).where(Notification.id == notif_id, Notification.organization_id == org_id)
    )
    if not notif:
        raise NotFoundError("Notification not found.")
    notif.is_read = True
    db.commit()
    return {"is_read": True}
