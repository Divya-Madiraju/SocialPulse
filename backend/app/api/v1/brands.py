"""Brand monitoring, competitor intelligence, and Share of Voice endpoints."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.deps import require_org_id, require_permission
from backend.app.api.v1.trends import _load_records_with_sentiment
from backend.app.core.database import get_db
from backend.app.core.exceptions import NotFoundError
from backend.app.models.brand_campaign import BrandProfile, CompetitorProfile
from backend.app.models.identity import User
from intelligence.brand_monitoring.monitor import analyze_brand_metrics
from intelligence.competitor_analytics.analyzer import compute_competitor_comparison

brands_router = APIRouter(prefix="/brands", tags=["Brand Intelligence"])
competitors_router = APIRouter(prefix="/competitors", tags=["Competitor Analytics"])


class BrandCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None
    keywords: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    negative_alert_threshold_pct: float = Field(default=35.0, ge=1, le=100)


class CompetitorCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    brand_id: str | None = None
    keywords: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    notes: str | None = None


@brands_router.get("")
def list_brands(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    records = _load_records_with_sentiment(db, org_id)
    brands = db.scalars(
        select(BrandProfile).where(BrandProfile.organization_id == org_id).order_by(BrandProfile.created_at.desc())
    ).all()
    result = []
    for b in brands:
        metrics = analyze_brand_metrics(
            brand_name=b.name,
            keywords=b.keywords_json or [b.name],
            hashtags=b.hashtags_json or [],
            records=records,
            negative_alert_threshold_pct=b.negative_alert_threshold_pct,
        )
        result.append(
            {
                "id": b.id,
                "name": b.name,
                "description": b.description,
                "keywords": b.keywords_json,
                "hashtags": b.hashtags_json,
                "negative_alert_threshold_pct": b.negative_alert_threshold_pct,
                "is_active": b.is_active,
                "metrics": metrics,
            }
        )
    return result


@brands_router.post("", status_code=201)
def create_brand(
    payload: BrandCreate,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("brands:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    brand = BrandProfile(
        organization_id=org_id,
        name=payload.name,
        description=payload.description,
        keywords_json=payload.keywords or [payload.name],
        hashtags_json=[h.lstrip("#").lower() for h in payload.hashtags],
        negative_alert_threshold_pct=payload.negative_alert_threshold_pct,
    )
    db.add(brand)
    db.commit()
    return {
        "id": brand.id,
        "name": brand.name,
        "keywords": brand.keywords_json,
        "hashtags": brand.hashtags_json,
        "negative_alert_threshold_pct": brand.negative_alert_threshold_pct,
    }


@brands_router.delete("/{brand_id}", status_code=204)
def delete_brand(
    brand_id: str,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("brands:write")),
    db: Session = Depends(get_db),
) -> None:
    brand = db.scalar(select(BrandProfile).where(BrandProfile.id == brand_id, BrandProfile.organization_id == org_id))
    if not brand:
        raise NotFoundError("Brand profile not found.")
    db.delete(brand)
    db.commit()


@competitors_router.get("")
def list_competitors(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    comps = db.scalars(
        select(CompetitorProfile).where(CompetitorProfile.organization_id == org_id)
    ).all()
    return [
        {
            "id": c.id,
            "brand_id": c.brand_id,
            "name": c.name,
            "keywords": c.keywords_json,
            "hashtags": c.hashtags_json,
            "notes": c.notes,
        }
        for c in comps
    ]


@competitors_router.post("", status_code=201)
def create_competitor(
    payload: CompetitorCreate,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("brands:write")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    comp = CompetitorProfile(
        organization_id=org_id,
        brand_id=payload.brand_id,
        name=payload.name,
        keywords_json=payload.keywords or [payload.name],
        hashtags_json=[h.lstrip("#").lower() for h in payload.hashtags],
        notes=payload.notes,
    )
    db.add(comp)
    db.commit()
    return {"id": comp.id, "name": comp.name, "keywords": comp.keywords_json, "hashtags": comp.hashtags_json}


@competitors_router.delete("/{comp_id}", status_code=204)
def delete_competitor(
    comp_id: str,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("brands:write")),
    db: Session = Depends(get_db),
) -> None:
    comp = db.scalar(
        select(CompetitorProfile).where(CompetitorProfile.id == comp_id, CompetitorProfile.organization_id == org_id)
    )
    if not comp:
        raise NotFoundError("Competitor profile not found.")
    db.delete(comp)
    db.commit()


@competitors_router.get("/share-of-voice")
def share_of_voice(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compare Share of Voice across all configured brands and competitors."""
    records = _load_records_with_sentiment(db, org_id)
    brands = db.scalars(select(BrandProfile).where(BrandProfile.organization_id == org_id)).all()
    comps = db.scalars(select(CompetitorProfile).where(CompetitorProfile.organization_id == org_id)).all()
    entities = [
        {"name": b.name, "role": "brand", "keywords": b.keywords_json, "hashtags": b.hashtags_json}
        for b in brands
    ] + [
        {"name": c.name, "role": "competitor", "keywords": c.keywords_json, "hashtags": c.hashtags_json}
        for c in comps
    ]
    return compute_competitor_comparison(entities=entities, records=records)
