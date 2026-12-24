"""Configurable composite trend scorer separating popularity from rapid growth."""

from dataclasses import dataclass


@dataclass(slots=True)
class TrendWeights:
    frequency: float = 0.25
    growth: float = 0.35
    source_diversity: float = 0.15
    recency: float = 0.15
    engagement: float = 0.10


def compute_popularity_score(
    *,
    mention_count: int,
    max_mentions: int,
    source_diversity: int,
    max_sources: int,
) -> float:
    """Measure sustained overall popularity on a 0-100 scale."""
    freq_norm = mention_count / max(1, max_mentions)
    div_norm = source_diversity / max(1, max_sources)
    return round(min(100.0, (0.75 * freq_norm + 0.25 * div_norm) * 100.0), 2)


def compute_trend_score(
    *,
    mention_count: int,
    max_mentions: int,
    growth_rate_pct: float,
    source_diversity: int,
    max_sources: int,
    recency_norm: float = 0.8,
    engagement_norm: float = 0.5,
    weights: TrendWeights | None = None,
) -> float:
    """Compute a 0-100 composite trend score highlighting fast-rising, multi-source topics."""
    w = weights or TrendWeights()
    freq_norm = min(1.0, mention_count / max(1, max_mentions))
    growth_norm = max(0.0, min(1.0, (growth_rate_pct + 50.0) / 250.0))
    div_norm = min(1.0, source_diversity / max(1, max_sources))
    rec_norm = max(0.0, min(1.0, recency_norm))
    eng_norm = max(0.0, min(1.0, engagement_norm))

    raw = (
        w.frequency * freq_norm
        + w.growth * growth_norm
        + w.source_diversity * div_norm
        + w.recency * rec_norm
        + w.engagement * eng_norm
    )
    weight_sum = w.frequency + w.growth + w.source_diversity + w.recency + w.engagement
    return round(min(100.0, (raw / max(0.01, weight_sum)) * 100.0), 2)
