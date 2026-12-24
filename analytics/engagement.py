"""Public engagement analytics strictly distinguishing missing (None) metrics from explicit zeroes."""

from collections import defaultdict
from typing import Any


def analyze_engagement(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate public likes, comments, shares, views, rates, and source-wise comparisons."""
    metrics = ("likes", "comments", "shares", "views")
    totals: dict[str, int] = dict.fromkeys(metrics, 0)
    present_counts: dict[str, int] = dict.fromkeys(metrics, 0)
    by_source: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"records": 0, "likes": 0, "comments": 0, "shares": 0, "views": 0, "has_metrics": False}
    )
    timeline: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"likes": 0, "comments": 0, "shares": 0, "views": 0}
    )

    top_posts: list[dict[str, Any]] = []
    for rec in records:
        src = str(rec.get("source_type") or "unknown")
        by_source[src]["records"] += 1
        eng = rec.get("engagement") or {}
        day = str(rec.get("published_at") or "")[:10]
        interactions = 0
        rec_has_any = False

        for m in metrics:
            val = eng.get(m)
            if isinstance(val, (int, float)):
                ival = int(val)
                totals[m] += ival
                present_counts[m] += 1
                by_source[src][m] += ival
                by_source[src]["has_metrics"] = True
                if day:
                    timeline[day][m] += ival
                if m in {"likes", "comments", "shares"}:
                    interactions += ival
                rec_has_any = True

        if rec_has_any:
            views_val = eng.get("views")
            rate = (
                round((interactions / int(views_val)) * 100.0, 2)
                if isinstance(views_val, (int, float)) and int(views_val) > 0
                else None
            )
            top_posts.append(
                {
                    "id": rec.get("id"),
                    "title": rec.get("title") or str(rec.get("text") or "")[:80],
                    "source_type": src,
                    "likes": eng.get("likes"),
                    "comments": eng.get("comments"),
                    "shares": eng.get("shares"),
                    "views": eng.get("views"),
                    "interactions": interactions,
                    "engagement_rate_pct": rate,
                }
            )

    summary_totals: dict[str, int | None] = {
        m: (totals[m] if present_counts[m] > 0 else None) for m in metrics
    }
    overall_interactions = sum(totals[m] for m in ("likes", "comments", "shares") if present_counts[m] > 0)
    overall_rate = (
        round((overall_interactions / totals["views"]) * 100.0, 2)
        if present_counts["views"] > 0 and totals["views"] > 0
        else None
    )

    return {
        "record_count": len(records),
        "totals": summary_totals,
        "coverage_counts": present_counts,
        "overall_engagement_rate_pct": overall_rate,
        "by_source": [
            {
                "source_type": src,
                "records": vals["records"],
                "likes": vals["likes"] if vals["has_metrics"] else None,
                "comments": vals["comments"] if vals["has_metrics"] else None,
                "shares": vals["shares"] if vals["has_metrics"] else None,
                "views": vals["views"] if vals["has_metrics"] else None,
            }
            for src, vals in sorted(by_source.items())
        ],
        "timeline": [{"date": d, **vals} for d, vals in sorted(timeline.items())],
        "top_content": sorted(top_posts, key=lambda x: x["interactions"], reverse=True)[:10],
        "note": "Null indicates the data source did not provide that metric (distinct from 0).",
    }
