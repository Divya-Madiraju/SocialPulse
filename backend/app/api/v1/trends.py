"""Trend detection, topic modeling, clustering, evolution, hashtag intelligence, and viral endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from backend.app.api.deps import require_org_id, require_permission
from backend.app.core.database import get_db
from backend.app.core.exceptions import NotFoundError
from backend.app.models.data_ingestion import RawContent
from backend.app.models.identity import User
from backend.app.models.nlp import SentimentResult
from backend.app.models.trends import (
    Topic,
    TopicAssignment,
    TopicEvolutionEvent,
    TrendRecord,
    ViralEvent,
)
from intelligence.trend_detection.detector import detect_trends
from intelligence.trend_detection.evolution import analyze_topic_evolution
from intelligence.trend_detection.hashtag_intel import analyze_hashtag_intelligence
from intelligence.trend_detection.viral import detect_viral_content
from nlp_engine.topic_modeling.clustering import cluster_documents
from nlp_engine.topic_modeling.lda_nmf import run_topic_modeling

trends_router = APIRouter(prefix="/trends", tags=["Trend Intelligence"])
topics_router = APIRouter(prefix="/topics", tags=["Topic Modeling"])
viral_router = APIRouter(prefix="/viral", tags=["Viral Content"])


class TopicModelRequest(BaseModel):
    method: str = Field(default="nmf", pattern=r"^(nmf|lda)$")
    n_topics: int = Field(default=5, ge=2, le=15)


class TopicRenameRequest(BaseModel):
    label: str = Field(min_length=2, max_length=160)


class ClusterRequest(BaseModel):
    method: str = Field(default="kmeans", pattern=r"^(kmeans|dbscan)$")
    n_clusters: int = Field(default=4, ge=2, le=12)


def _load_records_with_sentiment(db: Session, org_id: str) -> list[dict[str, Any]]:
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
            "category": raw.category,
            "hashtags": raw.processed.hashtags_json if raw.processed else [],
            "published_at": raw.published_at.isoformat(),
            "sentiment": lbl or "neutral",
            "sentiment_score": float(sc or 0.0),
            "engagement": (raw.metadata_json or {}).get("engagement", {}),
        }
        for raw, lbl, sc in rows
    ]


@trends_router.get("")
def get_trends(
    top_k: int = Query(default=25, ge=5, le=100),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Detect trending, emerging, spiking, popular, and declining keywords/hashtags."""
    records = _load_records_with_sentiment(db, org_id)
    result = detect_trends(records, top_k=top_k)

    # Persist latest trend snapshot for historical tracking
    db.execute(delete(TrendRecord).where(TrendRecord.organization_id == org_id))
    for item in result["trends"]:
        db.add(
            TrendRecord(
                organization_id=org_id,
                term=item["term"],
                term_type=item["term_type"],
                status=item["status"],
                mention_count=item["mention_count"],
                growth_rate_pct=item["growth_rate_pct"],
                source_diversity=item["source_diversity"],
                popularity_score=item["popularity_score"],
                trend_score=item["trend_score"],
                z_score=item["z_score"],
                avg_sentiment_score=item["avg_sentiment_score"],
                details_json={"early_count": item["early_count"], "recent_count": item["recent_count"]},
            )
        )
    db.commit()
    return result


@trends_router.get("/hashtags")
def get_hashtag_intel(
    top_k: int = Query(default=30, ge=5, le=100),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    return analyze_hashtag_intelligence(records, top_k=top_k)


@topics_router.post("/discover")
def discover_topics(
    payload: TopicModelRequest,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("nlp:run")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Run NMF or LDA topic modeling, persist topics, and compute window evolution events."""
    records = _load_records_with_sentiment(db, org_id)
    texts = [r["text"] for r in records]
    result = run_topic_modeling(texts, method=payload.method, n_topics=payload.n_topics)

    db.execute(delete(TopicAssignment).where(TopicAssignment.organization_id == org_id))
    db.execute(delete(Topic).where(Topic.organization_id == org_id))
    db.execute(delete(TopicEvolutionEvent).where(TopicEvolutionEvent.organization_id == org_id))
    db.flush()

    created_topics: list[dict[str, Any]] = []
    for t in result["topics"]:
        sent_vals = [records[idx]["sentiment_score"] for idx in t["doc_indices"]]
        avg_sent = round(sum(sent_vals) / max(1, len(sent_vals)), 4) if sent_vals else 0.0
        topic_row = Topic(
            organization_id=org_id,
            label=t["label"],
            auto_label=t["auto_label"],
            method=result["method"],
            keywords_json=t["keywords"],
            record_count=t["record_count"],
            coherence_score=t["coherence_score"],
            avg_sentiment_score=avg_sent,
        )
        db.add(topic_row)
        db.flush()
        for idx in t["doc_indices"]:
            db.add(
                TopicAssignment(
                    organization_id=org_id,
                    topic_id=topic_row.id,
                    raw_content_id=records[idx]["id"],
                    weight=1.0,
                )
            )
        created_topics.append(
            {
                "id": topic_row.id,
                "label": topic_row.label,
                "auto_label": topic_row.auto_label,
                "method": topic_row.method,
                "keywords": topic_row.keywords_json,
                "record_count": topic_row.record_count,
                "coherence_score": topic_row.coherence_score,
                "avg_sentiment_score": topic_row.avg_sentiment_score,
                "is_renamed_by_analyst": topic_row.is_renamed_by_analyst,
            }
        )

    # Evolution across early vs recent halves
    mid = max(2, len(texts) // 2)
    evolution_events: list[dict[str, Any]] = []
    if len(texts) >= 6:
        early = run_topic_modeling(texts[:mid], method=payload.method, n_topics=min(3, payload.n_topics))
        recent = run_topic_modeling(texts[mid:], method=payload.method, n_topics=min(3, payload.n_topics))
        evolution_events = analyze_topic_evolution(early["topics"], recent["topics"])
        for ev in evolution_events:
            db.add(
                TopicEvolutionEvent(
                    organization_id=org_id,
                    topic_label=ev["topic_label"],
                    event_type=ev["event_type"],
                    window_label=ev["window_label"],
                    similarity_score=ev["similarity_score"],
                    related_topics_json=ev["related_topics"],
                )
            )

    db.commit()
    return {
        "method": result["method"],
        "topics": created_topics,
        "similarity_matrix": result.get("similarity_matrix", []),
        "evolution_events": evolution_events,
    }


@topics_router.get("")
def list_topics(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    topics = db.scalars(
        select(Topic).where(Topic.organization_id == org_id).order_by(Topic.record_count.desc())
    ).all()
    events = db.scalars(
        select(TopicEvolutionEvent).where(TopicEvolutionEvent.organization_id == org_id)
    ).all()
    return {
        "topics": [
            {
                "id": t.id,
                "label": t.label,
                "auto_label": t.auto_label,
                "method": t.method,
                "keywords": t.keywords_json,
                "record_count": t.record_count,
                "coherence_score": t.coherence_score,
                "avg_sentiment_score": t.avg_sentiment_score,
                "is_renamed_by_analyst": t.is_renamed_by_analyst,
            }
            for t in topics
        ],
        "evolution_events": [
            {
                "topic_label": e.topic_label,
                "event_type": e.event_type,
                "window_label": e.window_label,
                "similarity_score": e.similarity_score,
                "related_topics": e.related_topics_json,
            }
            for e in events
        ],
    }


@topics_router.patch("/{topic_id}")
def rename_topic(
    topic_id: str,
    payload: TopicRenameRequest,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("nlp:run")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    topic = db.scalar(select(Topic).where(Topic.id == topic_id, Topic.organization_id == org_id))
    if not topic:
        raise NotFoundError("Topic not found.")
    topic.label = payload.label
    topic.is_renamed_by_analyst = True
    db.commit()
    return {"id": topic.id, "label": topic.label, "is_renamed_by_analyst": True}


@topics_router.post("/cluster")
def cluster_org_documents(
    payload: ClusterRequest,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    texts = [r["text"] for r in records]
    return cluster_documents(texts, method=payload.method, n_clusters=payload.n_clusters)


@viral_router.get("")
def get_viral_events(
    top_k: int = Query(default=10, ge=1, le=50),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    records = _load_records_with_sentiment(db, org_id)
    events = detect_viral_content(records, top_k=top_k)

    db.execute(delete(ViralEvent).where(ViralEvent.organization_id == org_id))
    for ev in events:
        db.add(
            ViralEvent(
                organization_id=org_id,
                raw_content_id=ev["raw_content_id"],
                label=ev["label"],
                viral_score=ev["viral_score"],
                growth_multiplier=ev["growth_multiplier"],
                engagement_total=ev["engagement_total"],
                confidence=ev["confidence"],
                indicators_json={"z_score": ev["z_score"], "views": ev["views"]},
            )
        )
    db.commit()
    return {"viral_events": events}
