"""Aggregate audience interest and topic affinity analysis (strictly non-individual)."""

from collections import Counter, defaultdict
from itertools import combinations
from typing import Any

INTEREST_TAXONOMY: dict[str, tuple[str, ...]] = {
    "Cloud & Infrastructure": ("cloud", "uptime", "downtime", "devops", "infrastructure", "api", "latency"),
    "AI & Analytics": ("ai", "analytics", "nlp", "sentiment", "trend", "dashboard", "data", "governance"),
    "Sustainability & Green Tech": ("sustainability", "sustainable", "compostable", "green", "eco", "packaging"),
    "Consumer Hardware": ("battery", "camera", "phone", "lens", "display", "mobile", "photography"),
    "Pricing & Value": ("pricing", "price", "tier", "refund", "billing", "subscription", "cost"),
    "Security & Privacy": ("privacy", "security", "compliance", "permissions", "encryption", "ethics"),
    "Marketing & Campaigns": ("campaign", "marketing", "brand", "engagement", "rollout", "launch"),
    "Customer Experience": ("support", "onboarding", "docs", "documentation", "ticket", "outage", "bug"),
}


def analyze_audience_interests(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Infer aggregate discussion interest themes without profiling identifiable individuals."""
    counts: Counter[str] = Counter()
    sent_totals: dict[str, list[float]] = defaultdict(list)
    affinities: Counter[tuple[str, str]] = Counter()
    timeline: dict[str, Counter[str]] = defaultdict(Counter)

    for rec in records:
        text = str(rec.get("text") or "").lower()
        day = str(rec.get("published_at") or "")[:10]
        sent = float(rec.get("sentiment_score") or 0.0)
        matched_cats: list[str] = []
        for category, kws in INTEREST_TAXONOMY.items():
            if any(kw in text for kw in kws):
                counts[category] += 1
                sent_totals[category].append(sent)
                if day:
                    timeline[day][category] += 1
                matched_cats.append(category)
        for a, b in combinations(sorted(matched_cats), 2):
            affinities[(a, b)] += 1

    total_docs = max(1, len(records))
    interests = [
        {
            "category": cat,
            "record_count": cnt,
            "share_pct": round((cnt / total_docs) * 100.0, 2),
            "avg_sentiment_score": round(sum(sent_totals[cat]) / max(1, len(sent_totals[cat])), 4),
        }
        for cat, cnt in counts.most_common()
    ]
    return {
        "interests": interests,
        "topic_affinities": [
            {"source": a, "target": b, "co_mentions": w}
            for (a, b), w in affinities.most_common(20)
        ],
        "timeline": [{"date": d, **dict(c)} for d, c in sorted(timeline.items())],
        "privacy_note": "Aggregated solely at corpus level; no individual profiling or sensitive attribute inference is performed.",
    }
