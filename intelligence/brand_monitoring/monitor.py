"""Brand monitoring and reputation analytics engine."""

from collections import Counter, defaultdict
from typing import Any


def matches_keywords(record: dict[str, Any], keywords: list[str], hashtags: list[str] | None = None) -> bool:
    """Return True if a record matches any configured brand/competitor/campaign term."""
    text = f"{record.get('title') or ''} {record.get('text') or ''}".lower()
    rec_tags = {str(t).lstrip("#").lower() for t in (record.get("hashtags") or [])}
    if any(kw.strip().lower() in text for kw in keywords if kw and kw.strip()):
        return True
    if hashtags:
        target_tags = {h.lstrip("#").lower() for h in hashtags if h and h.strip()}
        if rec_tags.intersection(target_tags):
            return True
    return False


def analyze_brand_metrics(
    *,
    brand_name: str,
    keywords: list[str],
    hashtags: list[str],
    records: list[dict[str, Any]],
    negative_alert_threshold_pct: float = 35.0,
) -> dict[str, Any]:
    """Compute mentions, sentiment breakdown, reputation score, timeline, and alerts for one brand."""
    matched = [r for r in records if matches_keywords(r, keywords or [brand_name], hashtags)]
    counts: Counter[str] = Counter({"positive": 0, "negative": 0, "neutral": 0})
    scores: list[float] = []
    daily: dict[str, Counter[str]] = defaultdict(Counter)
    source_counts: Counter[str] = Counter()
    tag_counts: Counter[str] = Counter()

    for rec in matched:
        lbl = str(rec.get("sentiment") or "neutral").lower()
        counts[lbl] += 1
        scores.append(float(rec.get("sentiment_score") or 0.0))
        day = str(rec.get("published_at") or "")[:10]
        if day:
            daily[day][lbl] += 1
        source_counts[str(rec.get("source_type") or "unknown")] += 1
        for tag in rec.get("hashtags") or []:
            tag_counts[str(tag).lower()] += 1

    total = len(matched)
    pos_pct = round((counts["positive"] / total) * 100.0, 2) if total else 0.0
    neg_pct = round((counts["negative"] / total) * 100.0, 2) if total else 0.0
    neu_pct = round((counts["neutral"] / total) * 100.0, 2) if total else 0.0
    avg_score = round(sum(scores) / total, 4) if total else 0.0
    # Reputation score on 0..100 scale centered at 50
    reputation_score = round(max(0.0, min(100.0, 50.0 + avg_score * 50.0)), 2)

    alerts: list[dict[str, Any]] = []
    if total >= 2 and neg_pct >= negative_alert_threshold_pct:
        alerts.append(
            {
                "severity": "critical" if neg_pct >= 55 else "warning",
                "type": "negative_sentiment_threshold",
                "message": (
                    f"{brand_name} negative sentiment ({neg_pct}%) exceeds configured threshold "
                    f"({negative_alert_threshold_pct}%)."
                ),
            }
        )

    return {
        "brand_name": brand_name,
        "total_mentions": total,
        "sentiment_distribution": dict(counts),
        "positive_pct": pos_pct,
        "negative_pct": neg_pct,
        "neutral_pct": neu_pct,
        "avg_sentiment_score": avg_score,
        "reputation_score": reputation_score,
        "timeline": [{"date": d, **dict(c)} for d, c in sorted(daily.items())],
        "by_source": dict(source_counts),
        "top_hashtags": [{"tag": t, "count": c} for t, c in tag_counts.most_common(10)],
        "alerts": alerts,
    }
