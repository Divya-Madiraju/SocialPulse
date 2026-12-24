"""NLP analysis execution and query endpoints: sentiment, emotion, keywords, hashtags, entities, summaries."""

from collections import Counter, defaultdict
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from backend.app.api.deps import require_org_id, require_permission
from backend.app.core.database import get_db
from backend.app.models.data_ingestion import RawContent
from backend.app.models.identity import User
from backend.app.models.nlp import (
    AspectSentiment,
    DiscussionSummary,
    EmotionResult,
    HashtagRecord,
    KeywordRecord,
    NamedEntity,
    SentimentResult,
)
from nlp_engine.emotion.classifier import EmotionAnalyzer
from nlp_engine.entity_recognition.ner import extract_entities
from nlp_engine.keyword_extraction.extractor import (
    compute_keyword_cooccurrence,
    extract_keywords_corpus,
    extract_keywords_single,
)
from nlp_engine.keyword_extraction.hashtags import build_hashtag_analytics
from nlp_engine.sentiment.aspect import AspectSentimentAnalyzer
from nlp_engine.sentiment.comparator import compare_sentiment_models
from nlp_engine.sentiment.lexicon import LexiconSentimentAnalyzer
from nlp_engine.summarization.summarizer import summarize_discussions

nlp_router = APIRouter(prefix="/nlp", tags=["NLP Engine"])
sentiment_router = APIRouter(prefix="/sentiment", tags=["Sentiment Analysis"])
emotion_router = APIRouter(prefix="/emotions", tags=["Emotion Detection"])
keyword_router = APIRouter(prefix="/keywords", tags=["Keyword Intelligence"])
hashtag_router = APIRouter(prefix="/hashtags", tags=["Hashtag Intelligence"])
entity_router = APIRouter(prefix="/entities", tags=["Named Entity Recognition"])
summary_router = APIRouter(prefix="/summaries", tags=["Discussion Summaries"])


class AnalyzeTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    target_terms: list[str] | None = None


class RunBatchNLPRequest(BaseModel):
    reprocess_all: bool = False
    target_terms: list[str] | None = None


@nlp_router.post("/analyze-text")
def analyze_single_text(
    payload: AnalyzeTextRequest,
    _: User = Depends(require_permission("nlp:run")),
) -> dict[str, Any]:
    """Run real-time sentiment, aspect, emotion, keyword, and NER analysis on a single text."""
    sent = LexiconSentimentAnalyzer().predict(payload.text)
    aspects = AspectSentimentAnalyzer().analyze(payload.text, target_terms=payload.target_terms)
    emotion = EmotionAnalyzer().predict(payload.text)
    keywords = extract_keywords_single(payload.text, top_k=10)
    entities = extract_entities(payload.text, custom_brands=payload.target_terms)
    return {
        "sentiment": {
            "label": sent.label,
            "score": sent.score,
            "confidence": sent.confidence,
            "model_name": sent.model_name,
            "sentence_scores": sent.sentence_scores,
            "explanation": sent.explanation,
            "limitations": sent.limitations,
        },
        "aspects": [
            {
                "aspect": a.aspect,
                "label": a.label,
                "score": a.score,
                "confidence": a.confidence,
                "evidence_snippet": a.evidence_snippet,
            }
            for a in aspects
        ],
        "emotion": {
            "primary_emotion": emotion.primary_emotion,
            "confidence": emotion.confidence,
            "scores": emotion.scores,
            "model_name": emotion.model_name,
            "limitations": emotion.limitations,
        },
        "keywords": keywords,
        "entities": [
            {"text": e.text, "entity_type": e.entity_type, "confidence": e.confidence}
            for e in entities
        ],
    }


def run_nlp_batch_for_org(
    db: Session,
    org_id: str,
    *,
    reprocess_all: bool = False,
    target_terms: list[str] | None = None,
) -> dict[str, Any]:
    """Execute NLP enrichment over ingested records for an organization."""
    raws = list(
        db.scalars(
            select(RawContent)
            .options(selectinload(RawContent.processed))
            .where(RawContent.organization_id == org_id, RawContent.is_deleted.is_(False))
            .order_by(RawContent.published_at.asc())
        ).all()
    )
    if not raws:
        return {"processed_count": 0, "skipped_count": 0}

    existing_ids: set[str] = set()
    if reprocess_all:
        for model in (SentimentResult, AspectSentiment, EmotionResult, KeywordRecord, HashtagRecord, NamedEntity):
            db.execute(delete(model).where(model.organization_id == org_id))
        db.flush()
    else:
        existing_ids = set(
            db.scalars(select(SentimentResult.raw_content_id).where(SentimentResult.organization_id == org_id)).all()
        )

    sent_engine = LexiconSentimentAnalyzer()
    aspect_engine = AspectSentimentAnalyzer()
    emotion_engine = EmotionAnalyzer()

    processed_count = 0
    for raw in raws:
        if raw.id in existing_ids:
            continue
        text = raw.processed.cleaned_text if raw.processed else raw.original_text
        sent = sent_engine.predict(text)
        db.add(
            SentimentResult(
                organization_id=org_id,
                raw_content_id=raw.id,
                model_name=sent.model_name,
                label=sent.label,
                score=sent.score,
                confidence=sent.confidence,
                sentence_scores_json=sent.sentence_scores,
                explanation=sent.explanation,
            )
        )

        for asp in aspect_engine.analyze(text, target_terms=target_terms):
            db.add(
                AspectSentiment(
                    organization_id=org_id,
                    raw_content_id=raw.id,
                    aspect=asp.aspect,
                    label=asp.label,
                    score=asp.score,
                    confidence=asp.confidence,
                    evidence_snippet=asp.evidence_snippet,
                )
            )

        emo = emotion_engine.predict(text)
        db.add(
            EmotionResult(
                organization_id=org_id,
                raw_content_id=raw.id,
                primary_emotion=emo.primary_emotion,
                confidence=emo.confidence,
                scores_json=emo.scores,
                model_name=emo.model_name,
            )
        )

        for kw in extract_keywords_single(text, top_k=8):
            db.add(
                KeywordRecord(
                    organization_id=org_id,
                    raw_content_id=raw.id,
                    term=kw["term"],
                    relevance_score=kw["relevance_score"],
                    frequency=kw["frequency"],
                    sentiment_label=sent.label,
                )
            )

        tags = raw.processed.hashtags_json if raw.processed else []
        for tag in tags:
            db.add(
                HashtagRecord(
                    organization_id=org_id,
                    raw_content_id=raw.id,
                    tag=tag.lower(),
                    sentiment_label=sent.label,
                    sentiment_score=sent.score,
                    published_at=raw.published_at,
                )
            )

        for ent in extract_entities(text, custom_brands=target_terms):
            db.add(
                NamedEntity(
                    organization_id=org_id,
                    raw_content_id=raw.id,
                    text=ent.text,
                    entity_type=ent.entity_type,
                    confidence=ent.confidence,
                    sentiment_label=sent.label,
                )
            )
        processed_count += 1

    db.commit()
    return {"processed_count": processed_count, "skipped_count": len(raws) - processed_count}


@nlp_router.post("/run-batch")
def run_batch_analysis(
    payload: RunBatchNLPRequest,
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("nlp:run")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Run sentiment, aspect, emotion, keyword, hashtag, and NER extraction across stored records."""
    return run_nlp_batch_for_org(
        db, org_id, reprocess_all=payload.reprocess_all, target_terms=payload.target_terms
    )


@sentiment_router.get("/overview")
def sentiment_overview(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Aggregate sentiment distribution, average score/confidence, timeline, source & aspect breakdowns."""
    rows = db.execute(
        select(SentimentResult, RawContent.published_at, RawContent.source_type)
        .join(RawContent, RawContent.id == SentimentResult.raw_content_id)
        .where(SentimentResult.organization_id == org_id, RawContent.is_deleted.is_(False))
        .order_by(RawContent.published_at.asc())
    ).all()

    dist: Counter[str] = Counter({"positive": 0, "negative": 0, "neutral": 0})
    daily: dict[str, dict[str, Any]] = defaultdict(lambda: {"positive": 0, "negative": 0, "neutral": 0, "scores": []})
    by_source: dict[str, Counter[str]] = defaultdict(Counter)
    total_score = 0.0
    total_conf = 0.0

    for sr, pub_at, src_type in rows:
        dist[sr.label] += 1
        total_score += sr.score
        total_conf += sr.confidence
        day_key = pub_at.strftime("%Y-%m-%d")
        daily[day_key][sr.label] += 1
        daily[day_key]["scores"].append(sr.score)
        by_source[src_type][sr.label] += 1

    total = len(rows)
    timeline = [
        {
            "date": d,
            "positive": vals["positive"],
            "negative": vals["negative"],
            "neutral": vals["neutral"],
            "avg_score": round(sum(vals["scores"]) / max(1, len(vals["scores"])), 4),
        }
        for d, vals in sorted(daily.items())
    ]

    aspect_rows = db.scalars(
        select(AspectSentiment).where(AspectSentiment.organization_id == org_id)
    ).all()
    aspect_agg: dict[str, dict[str, Any]] = defaultdict(lambda: {"positive": 0, "negative": 0, "neutral": 0, "scores": []})
    for ar in aspect_rows:
        aspect_agg[ar.aspect][ar.label] += 1
        aspect_agg[ar.aspect]["scores"].append(ar.score)

    return {
        "total_analyzed": total,
        "distribution": dict(dist),
        "avg_sentiment_score": round(total_score / total, 4) if total else 0.0,
        "avg_confidence": round(total_conf / total, 4) if total else 0.0,
        "timeline": timeline,
        "by_source": [
            {"source_type": s, **dict(c)} for s, c in sorted(by_source.items())
        ],
        "by_aspect": [
            {
                "aspect": a,
                "positive": v["positive"],
                "negative": v["negative"],
                "neutral": v["neutral"],
                "avg_score": round(sum(v["scores"]) / max(1, len(v["scores"])), 4),
            }
            for a, v in sorted(aspect_agg.items())
        ],
        "disclaimer": "Sentiment predictions include confidence scores and are probabilistic, not guaranteed facts.",
    }


@sentiment_router.get("/compare-models")
def compare_models(
    _: User = Depends(require_permission("analytics:read")),
) -> dict[str, Any]:
    """Run reproducible comparison across lexicon, Logistic Regression, Naive Bayes, and Linear SVM."""
    return compare_sentiment_models()


@emotion_router.get("/overview")
def emotion_overview(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Aggregate 10-emotion distribution and daily trend."""
    rows = db.execute(
        select(EmotionResult, RawContent.published_at)
        .join(RawContent, RawContent.id == EmotionResult.raw_content_id)
        .where(EmotionResult.organization_id == org_id, RawContent.is_deleted.is_(False))
        .order_by(RawContent.published_at.asc())
    ).all()

    counts: Counter[str] = Counter()
    score_sums: dict[str, float] = defaultdict(float)
    timeline_map: dict[str, Counter[str]] = defaultdict(Counter)
    for er, pub_at in rows:
        counts[er.primary_emotion] += 1
        timeline_map[pub_at.strftime("%Y-%m-%d")][er.primary_emotion] += 1
        for emo, sc in (er.scores_json or {}).items():
            score_sums[emo] += float(sc)

    total = len(rows)
    return {
        "total_analyzed": total,
        "distribution": [{"emotion": e, "count": c, "avg_score": round(score_sums[e] / max(1, total), 4)} for e, c in counts.most_common()],
        "timeline": [{"date": d, **dict(c)} for d, c in sorted(timeline_map.items())],
    }


@keyword_router.get("")
def get_keywords(
    top_k: int = Query(default=25, ge=5, le=100),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return TF-IDF corpus keywords, sentiment associations, and co-occurrence network."""
    raws = db.execute(
        select(RawContent.original_text, SentimentResult.label)
        .outerjoin(SentimentResult, SentimentResult.raw_content_id == RawContent.id)
        .where(RawContent.organization_id == org_id, RawContent.is_deleted.is_(False))
    ).all()
    texts = [r[0] for r in raws]
    keywords = extract_keywords_corpus(texts, top_k=top_k)

    # Enrich keywords with stored sentiment breakdown
    kw_rows = db.scalars(select(KeywordRecord).where(KeywordRecord.organization_id == org_id)).all()
    sent_map: dict[str, Counter[str]] = defaultdict(Counter)
    for kr in kw_rows:
        if kr.sentiment_label:
            sent_map[kr.term][kr.sentiment_label] += 1

    for kw in keywords:
        kw["sentiment_breakdown"] = dict(sent_map.get(kw["term"], {}))

    cooccur = compute_keyword_cooccurrence(texts, max_pairs=35)
    return {"keywords": keywords, "cooccurrence": cooccur}


@hashtag_router.get("")
def get_hashtags(
    top_k: int = Query(default=30, ge=5, le=100),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return hashtag leaderboard, emerging/declining tags, sentiment, and co-occurrence graph."""
    rows = db.execute(
        select(RawContent, SentimentResult.label, SentimentResult.score)
        .options(selectinload(RawContent.processed))
        .outerjoin(SentimentResult, SentimentResult.raw_content_id == RawContent.id)
        .where(RawContent.organization_id == org_id, RawContent.is_deleted.is_(False))
    ).all()
    payload = [
        {
            "text": raw.original_text,
            "hashtags": raw.processed.hashtags_json if raw.processed else None,
            "sentiment": lbl or "neutral",
            "sentiment_score": sc or 0.0,
            "published_at": raw.published_at.isoformat(),
        }
        for raw, lbl, sc in rows
    ]
    return build_hashtag_analytics(payload, top_k=top_k)


@entity_router.get("")
def get_entities(
    entity_type: str | None = Query(default=None),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Aggregate extracted named entities grouped by type and sentiment."""
    stmt = select(NamedEntity).where(NamedEntity.organization_id == org_id)
    if entity_type:
        stmt = stmt.where(NamedEntity.entity_type == entity_type.upper())
    rows = db.scalars(stmt).all()

    agg: dict[tuple[str, str], dict[str, Any]] = {}
    type_counts: Counter[str] = Counter()
    for ent in rows:
        type_counts[ent.entity_type] += 1
        key = (ent.text, ent.entity_type)
        bucket = agg.setdefault(
            key,
            {"text": ent.text, "entity_type": ent.entity_type, "count": 0, "positive": 0, "negative": 0, "neutral": 0, "avg_confidence": 0.0, "_conf_sum": 0.0},
        )
        bucket["count"] += 1
        bucket["_conf_sum"] += ent.confidence
        if ent.sentiment_label in {"positive", "negative", "neutral"}:
            bucket[ent.sentiment_label] += 1

    entities = []
    for item in sorted(agg.values(), key=lambda x: x["count"], reverse=True):
        conf_sum = item.pop("_conf_sum")
        item["avg_confidence"] = round(conf_sum / max(1, item["count"]), 3)
        entities.append(item)

    return {"entities": entities, "by_type": dict(type_counts)}


@summary_router.post("/generate")
def generate_summary(
    scope_type: str = Query(default="overall"),
    scope_key: str | None = Query(default=None),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate and persist a traceable discussion summary for the selected scope."""
    rows = db.execute(
        select(RawContent, SentimentResult.label, SentimentResult.score)
        .outerjoin(SentimentResult, SentimentResult.raw_content_id == RawContent.id)
        .where(RawContent.organization_id == org_id, RawContent.is_deleted.is_(False))
    ).all()
    items = []
    for raw, lbl, sc in rows:
        if scope_key and scope_key.lower() not in raw.original_text.lower() and (raw.category or "").lower() != scope_key.lower():
            continue
        items.append({"id": raw.id, "text": raw.original_text, "sentiment": lbl or "neutral", "score": sc or 0.0})

    summary = summarize_discussions(items, scope_type=scope_type, scope_key=scope_key)
    record = DiscussionSummary(
        organization_id=org_id,
        scope_type=scope_type,
        scope_key=scope_key,
        summary_text=summary["summary_text"],
        positive_highlights_json=summary["positive_highlights"],
        negative_highlights_json=summary["negative_highlights"],
        key_themes_json=summary["key_themes"],
        source_record_ids_json=summary["source_record_ids"],
        record_count=summary["record_count"],
    )
    db.add(record)
    db.commit()
    summary["id"] = record.id
    summary["created_at"] = record.created_at.isoformat()
    return summary


@summary_router.get("")
def list_summaries(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    items = db.scalars(
        select(DiscussionSummary)
        .where(DiscussionSummary.organization_id == org_id)
        .order_by(DiscussionSummary.created_at.desc())
        .limit(25)
    ).all()
    return [
        {
            "id": s.id,
            "scope_type": s.scope_type,
            "scope_key": s.scope_key,
            "summary_text": s.summary_text,
            "positive_highlights": s.positive_highlights_json,
            "negative_highlights": s.negative_highlights_json,
            "key_themes": s.key_themes_json,
            "source_record_ids": s.source_record_ids_json,
            "record_count": s.record_count,
            "created_at": s.created_at.isoformat(),
        }
        for s in items
    ]
