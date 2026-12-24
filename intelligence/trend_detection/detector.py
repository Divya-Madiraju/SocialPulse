"""Trending, emerging, growing, declining, and spiking discussion detection."""

from collections import Counter, defaultdict
from typing import Any

import numpy as np

from data_engine.preprocessing.nlp_prep import tokenize
from intelligence.trend_detection.scorer import (
    TrendWeights,
    compute_popularity_score,
    compute_trend_score,
)


def detect_trends(
    records: list[dict[str, Any]],
    *,
    top_k: int = 25,
    weights: TrendWeights | None = None,
) -> dict[str, Any]:
    """Identify emerging, growing, popular, declining, and spiking keywords/hashtags."""
    if not records:
        return {"trends": [], "emerging": [], "spiking": [], "popular": [], "declining": []}

    ordered = sorted(records, key=lambda r: str(r.get("published_at") or ""))
    midpoint = max(1, len(ordered) // 2)

    total_counts: Counter[str] = Counter()
    early_counts: Counter[str] = Counter()
    recent_counts: Counter[str] = Counter()
    term_types: dict[str, str] = {}
    sources_by_term: dict[str, set[str]] = defaultdict(set)
    sent_scores: dict[str, list[float]] = defaultdict(list)
    eng_scores: dict[str, list[float]] = defaultdict(list)
    daily_buckets: dict[str, Counter[str]] = defaultdict(Counter)

    for idx, rec in enumerate(ordered):
        text = str(rec.get("text") or "")
        src = str(rec.get("source_type") or "unknown")
        day = str(rec.get("published_at") or "")[:10]
        sent = float(rec.get("sentiment_score") or 0.0)
        eng = rec.get("engagement") or {}
        eng_val = sum(v for v in eng.values() if isinstance(v, (int, float)))
        is_recent = idx >= midpoint

        toks = set(tokenize(text, remove_stopwords=True, lemmatize=False))
        for tok in toks:
            if len(tok) < 3:
                continue
            total_counts[tok] += 1
            term_types.setdefault(tok, "keyword")
            sources_by_term[tok].add(src)
            sent_scores[tok].append(sent)
            if eng_val > 0:
                eng_scores[tok].append(float(eng_val))
            daily_buckets[tok][day] += 1
            if is_recent:
                recent_counts[tok] += 1
            else:
                early_counts[tok] += 1

        for tag in rec.get("hashtags") or []:
            clean_tag = f"#{str(tag).lstrip('#').lower()}"
            total_counts[clean_tag] += 1
            term_types[clean_tag] = "hashtag"
            sources_by_term[clean_tag].add(src)
            sent_scores[clean_tag].append(sent)
            if eng_val > 0:
                eng_scores[clean_tag].append(float(eng_val))
            daily_buckets[clean_tag][day] += 1
            if is_recent:
                recent_counts[clean_tag] += 1
            else:
                early_counts[clean_tag] += 1

    if not total_counts:
        return {"trends": [], "emerging": [], "spiking": [], "popular": [], "declining": []}

    max_mentions = max(total_counts.values())
    max_sources = max(len(s) for s in sources_by_term.values())
    max_eng = max((sum(v) / len(v) for v in eng_scores.values() if v), default=1.0)
    all_days = sorted({str(r.get("published_at") or "")[:10] for r in ordered if r.get("published_at")})

    items: list[dict[str, Any]] = []
    for term, count in total_counts.items():
        if count < 2:
            continue
        early = early_counts[term]
        recent = recent_counts[term]
        growth_pct = round(((recent - early) / max(1, early)) * 100.0, 2)
        series = [daily_buckets[term].get(d, 0) for d in all_days] or [count]
        mean = float(np.mean(series))
        std = float(np.std(series))
        z_score = round((series[-1] - mean) / std, 3) if std > 0 else 0.0

        src_div = len(sources_by_term[term])
        recency_norm = recent / max(1, count)
        avg_eng = (sum(eng_scores[term]) / len(eng_scores[term])) if eng_scores[term] else 0.0
        eng_norm = avg_eng / max(1.0, max_eng)

        popularity = compute_popularity_score(
            mention_count=count,
            max_mentions=max_mentions,
            source_diversity=src_div,
            max_sources=max_sources,
        )
        t_score = compute_trend_score(
            mention_count=count,
            max_mentions=max_mentions,
            growth_rate_pct=growth_pct,
            source_diversity=src_div,
            max_sources=max_sources,
            recency_norm=recency_norm,
            engagement_norm=eng_norm,
            weights=weights,
        )

        # Clearly separate popular vs rapidly growing / emerging / spiking
        if z_score >= 1.75 and recent >= 2:
            status = "spiking"
        elif early == 0 and recent >= 2:
            status = "emerging"
        elif growth_pct >= 50:
            status = "growing"
        elif growth_pct <= -40:
            status = "declining"
        else:
            status = "popular"

        items.append(
            {
                "term": term,
                "term_type": term_types[term],
                "status": status,
                "mention_count": count,
                "early_count": early,
                "recent_count": recent,
                "growth_rate_pct": growth_pct,
                "source_diversity": src_div,
                "popularity_score": popularity,
                "trend_score": t_score,
                "z_score": z_score,
                "avg_sentiment_score": round(sum(sent_scores[term]) / max(1, len(sent_scores[term])), 4),
            }
        )

    ranked = sorted(items, key=lambda x: (x["trend_score"], x["growth_rate_pct"]), reverse=True)[:top_k]
    return {
        "trends": ranked,
        "emerging": [i for i in ranked if i["status"] in {"emerging", "growing"}],
        "spiking": [i for i in ranked if i["status"] == "spiking"],
        "popular": sorted(items, key=lambda x: x["popularity_score"], reverse=True)[:10],
        "declining": [i for i in ranked if i["status"] == "declining"],
    }
