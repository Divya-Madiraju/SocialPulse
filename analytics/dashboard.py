"""Executive Business Intelligence dashboard aggregations and custom KPI evaluator."""

from collections import Counter, defaultdict
from typing import Any


def build_executive_dashboard(
    *,
    records: list[dict[str, Any]],
    total_sources: int,
    active_jobs: int,
    total_topics: int,
    unread_alerts: int,
    trends: dict[str, Any],
) -> dict[str, Any]:
    """Assemble executive overview KPIs strictly from stored organization records."""
    dist: Counter[str] = Counter({"positive": 0, "negative": 0, "neutral": 0})
    source_dist: Counter[str] = Counter()
    lang_dist: Counter[str] = Counter()
    daily: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"positive": 0, "negative": 0, "neutral": 0, "total": 0}
    )
    scores: list[float] = []
    unique_hashtags: set[str] = set()
    synthetic_count = 0

    for rec in records:
        lbl = str(rec.get("sentiment") or "neutral").lower()
        dist[lbl] += 1
        scores.append(float(rec.get("sentiment_score") or 0.0))
        source_dist[str(rec.get("source_type") or "unknown")] += 1
        if rec.get("language"):
            lang_dist[str(rec["language"])] += 1
        if rec.get("is_synthetic"):
            synthetic_count += 1
        for tag in rec.get("hashtags") or []:
            unique_hashtags.add(str(tag).lower())
        day = str(rec.get("published_at") or "")[:10]
        if day:
            daily[day][lbl] += 1
            daily[day]["total"] += 1

    total = len(records)
    return {
        "kpis": {
            "total_records": total,
            "processed_records": total,
            "total_sources": total_sources,
            "active_jobs": active_jobs,
            "total_topics": total_topics,
            "total_hashtags": len(unique_hashtags),
            "positive_count": dist["positive"],
            "negative_count": dist["negative"],
            "neutral_count": dist["neutral"],
            "avg_sentiment_score": round(sum(scores) / total, 4) if total else 0.0,
            "unread_alerts": unread_alerts,
            "synthetic_record_count": synthetic_count,
        },
        "contains_synthetic_data": synthetic_count > 0,
        "sentiment_distribution": dict(dist),
        "sentiment_timeline": [{"date": d, **vals} for d, vals in sorted(daily.items())],
        "source_distribution": [{"source_type": s, "count": c} for s, c in source_dist.most_common()],
        "language_distribution": [{"language": lang, "count": c} for lang, c in lang_dist.most_common()],
        "trending_topics": trends.get("trends", [])[:8],
        "emerging_topics": trends.get("emerging", [])[:6],
    }


def evaluate_custom_kpi(
    *,
    metric_type: str,
    records: list[dict[str, Any]],
    filter_keyword: str | None = None,
    filter_source_type: str | None = None,
) -> float:
    """Compute a user-defined KPI from live filtered organization records."""
    subset = records
    if filter_source_type:
        subset = [r for r in subset if str(r.get("source_type") or "").lower() == filter_source_type.lower()]
    if filter_keyword:
        kw = filter_keyword.lower()
        subset = [r for r in subset if kw in str(r.get("text") or "").lower()]

    if not subset:
        return 0.0
    if metric_type == "count":
        return float(len(subset))
    if metric_type == "positive_pct":
        return round(sum(1 for r in subset if r.get("sentiment") == "positive") / len(subset) * 100.0, 2)
    if metric_type == "negative_pct":
        return round(sum(1 for r in subset if r.get("sentiment") == "negative") / len(subset) * 100.0, 2)
    if metric_type == "avg_score":
        return round(sum(float(r.get("sentiment_score") or 0.0) for r in subset) / len(subset), 4)
    if metric_type == "engagement_sum":
        total = 0
        for r in subset:
            eng = r.get("engagement") or {}
            total += sum(int(v) for k, v in eng.items() if k in {"likes", "comments", "shares"} and isinstance(v, (int, float)))
        return float(total)
    return 0.0
