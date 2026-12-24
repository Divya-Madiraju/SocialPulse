"""Marketing campaign performance analytics and cross-campaign comparison."""

from collections import Counter, defaultdict
from typing import Any

from analytics.engagement import analyze_engagement
from intelligence.brand_monitoring.monitor import matches_keywords


def evaluate_campaign(
    *,
    campaign_id: str,
    name: str,
    keywords: list[str],
    hashtags: list[str],
    records: list[dict[str, Any]],
    total_org_records: int,
    budget_usd: float | None = None,
) -> dict[str, Any]:
    """Compute campaign mentions, sentiment ratios, growth, hashtags, engagement, and SoV."""
    matched = [r for r in records if matches_keywords(r, keywords, hashtags)]
    matched_sorted = sorted(matched, key=lambda r: str(r.get("published_at") or ""))

    counts: Counter[str] = Counter({"positive": 0, "negative": 0, "neutral": 0})
    daily: dict[str, Counter[str]] = defaultdict(Counter)
    tag_counts: Counter[str] = Counter()

    for rec in matched_sorted:
        lbl = str(rec.get("sentiment") or "neutral").lower()
        counts[lbl] += 1
        day = str(rec.get("published_at") or "")[:10]
        if day:
            daily[day][lbl] += 1
        for tag in rec.get("hashtags") or []:
            tag_counts[str(tag).lower()] += 1

    total = len(matched)
    mid = max(1, total // 2)
    early = len(matched_sorted[:mid]) if total > 1 else 0
    recent = len(matched_sorted[mid:]) if total > 1 else total
    growth_pct = round(((recent - early) / max(1, early)) * 100.0, 2) if total > 1 else 0.0
    eng = analyze_engagement(matched)

    cost_per_mention = (
        round(budget_usd / total, 2)
        if budget_usd is not None and budget_usd > 0 and total > 0
        else None
    )

    return {
        "campaign_id": campaign_id,
        "name": name,
        "total_mentions": total,
        "share_of_voice_pct": round((total / max(1, total_org_records)) * 100.0, 2) if total_org_records else 0.0,
        "positive_pct": round((counts["positive"] / total) * 100.0, 2) if total else 0.0,
        "negative_pct": round((counts["negative"] / total) * 100.0, 2) if total else 0.0,
        "neutral_pct": round((counts["neutral"] / total) * 100.0, 2) if total else 0.0,
        "growth_rate_pct": growth_pct,
        "sentiment_distribution": dict(counts),
        "timeline": [{"date": d, **dict(c)} for d, c in sorted(daily.items())],
        "top_hashtags": [{"tag": t, "count": c} for t, c in tag_counts.most_common(10)],
        "engagement_totals": eng["totals"],
        "engagement_rate_pct": eng["overall_engagement_rate_pct"],
        "budget_usd": budget_usd,
        "cost_per_mention_usd": cost_per_mention,
    }
