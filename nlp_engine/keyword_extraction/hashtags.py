"""Hashtag extraction, co-occurrence graphs, growth rate, and related tag discovery."""

import re
from collections import Counter, defaultdict
from itertools import combinations
from typing import Any

_HASHTAG_RE = re.compile(r"(?<!\w)#([A-Za-z0-9_]{2,64})")


def extract_hashtags(text: str) -> list[str]:
    """Return deduplicated lowercase hashtags (without leading '#')."""
    return list(dict.fromkeys(h.lower() for h in _HASHTAG_RE.findall(text or "")))


def build_hashtag_analytics(
    records: list[dict[str, Any]],
    *,
    top_k: int = 30,
) -> dict[str, Any]:
    """Compute frequency, sentiment breakdown, growth proxy, and co-occurrence network."""
    tag_counts: Counter[str] = Counter()
    sentiment_buckets: dict[str, Counter[str]] = defaultdict(Counter)
    score_totals: dict[str, float] = defaultdict(float)
    cooccur: Counter[tuple[str, str]] = Counter()

    # Sort chronologically to compare earlier vs recent halves for growth rate
    ordered = sorted(records, key=lambda r: str(r.get("published_at") or ""))
    midpoint = max(1, len(ordered) // 2)
    early_counts: Counter[str] = Counter()
    recent_counts: Counter[str] = Counter()

    for idx, rec in enumerate(ordered):
        tags = rec.get("hashtags")
        if tags is None:
            tags = extract_hashtags(str(rec.get("text") or ""))
        tags = list(dict.fromkeys(str(t).lstrip("#").lower() for t in tags if t))
        sent_label = str(rec.get("sentiment") or "neutral").lower()
        sent_score = float(rec.get("sentiment_score") or 0.0)

        for tag in tags:
            tag_counts[tag] += 1
            sentiment_buckets[tag][sent_label] += 1
            score_totals[tag] += sent_score
            if idx < midpoint:
                early_counts[tag] += 1
            else:
                recent_counts[tag] += 1

        for a, b in combinations(sorted(tags), 2):
            cooccur[(a, b)] += 1

    leaderboard: list[dict[str, Any]] = []
    for tag, count in tag_counts.most_common(top_k):
        early = early_counts[tag]
        recent = recent_counts[tag]
        growth_pct = round(((recent - early) / max(1, early)) * 100.0, 2)
        related = sorted(
            [
                {"tag": b if a == tag else a, "weight": w}
                for (a, b), w in cooccur.items()
                if a == tag or b == tag
            ],
            key=lambda x: x["weight"],
            reverse=True,
        )[:5]
        leaderboard.append(
            {
                "tag": tag,
                "count": count,
                "early_count": early,
                "recent_count": recent,
                "growth_rate_pct": growth_pct,
                "avg_sentiment_score": round(score_totals[tag] / count, 4),
                "sentiment_breakdown": dict(sentiment_buckets[tag]),
                "related_hashtags": related,
                "status": "emerging" if growth_pct >= 50 else ("declining" if growth_pct <= -40 else "steady"),
            }
        )

    edges = [
        {"source": a, "target": b, "weight": w}
        for (a, b), w in cooccur.most_common(50)
    ]
    return {
        "top_hashtags": leaderboard,
        "emerging_hashtags": [h for h in leaderboard if h["status"] == "emerging"],
        "declining_hashtags": [h for h in leaderboard if h["status"] == "declining"],
        "network_edges": edges,
        "total_unique_hashtags": len(tag_counts),
    }
