"""Hashtag intelligence helper combining co-occurrence, velocity, and sentiment status."""

from typing import Any

from nlp_engine.keyword_extraction.hashtags import build_hashtag_analytics


def analyze_hashtag_intelligence(records: list[dict[str, Any]], *, top_k: int = 30) -> dict[str, Any]:
    """Produce enriched hashtag intelligence with rising/falling segments and network graph."""
    base = build_hashtag_analytics(records, top_k=top_k)
    ranked = sorted(
        base["top_hashtags"],
        key=lambda item: (item["growth_rate_pct"] * 0.4 + item["count"] * 10),
        reverse=True,
    )
    return {
        **base,
        "ranked_intelligence": ranked,
        "summary": {
            "total_unique": base["total_unique_hashtags"],
            "emerging_count": len(base["emerging_hashtags"]),
            "declining_count": len(base["declining_hashtags"]),
            "edge_count": len(base["network_edges"]),
        },
    }
