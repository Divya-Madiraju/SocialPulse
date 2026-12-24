"""Competitor intelligence and Share of Voice benchmarking."""

from typing import Any

from intelligence.brand_monitoring.monitor import analyze_brand_metrics


def compute_competitor_comparison(
    *,
    entities: list[dict[str, Any]],
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare brands and competitors using actual collected mentions only.

    entities: list of {"name": str, "role": "brand"|"competitor", "keywords": list[str], "hashtags": list[str]}
    """
    rows: list[dict[str, Any]] = []
    total_mentions_all = 0
    for ent in entities:
        metrics = analyze_brand_metrics(
            brand_name=ent["name"],
            keywords=ent.get("keywords") or [ent["name"]],
            hashtags=ent.get("hashtags") or [],
            records=records,
        )
        # Engagement totals only where metrics were explicitly present
        eng_totals = {"likes": 0, "comments": 0, "shares": 0, "views": 0}
        eng_present = False
        for rec in records:
            text = f"{rec.get('title') or ''} {rec.get('text') or ''}".lower()
            kws = [k.lower() for k in (ent.get("keywords") or [ent["name"]])]
            if not any(k in text for k in kws):
                continue
            eng = rec.get("engagement") or {}
            for key in eng_totals:
                val = eng.get(key)
                if isinstance(val, (int, float)):
                    eng_totals[key] += int(val)
                    eng_present = True

        total_mentions_all += metrics["total_mentions"]
        rows.append(
            {
                "name": ent["name"],
                "role": ent.get("role", "competitor"),
                "total_mentions": metrics["total_mentions"],
                "positive_pct": metrics["positive_pct"],
                "negative_pct": metrics["negative_pct"],
                "neutral_pct": metrics["neutral_pct"],
                "avg_sentiment_score": metrics["avg_sentiment_score"],
                "reputation_score": metrics["reputation_score"],
                "top_hashtags": metrics["top_hashtags"][:5],
                "engagement": eng_totals if eng_present else None,
            }
        )

    for row in rows:
        row["share_of_voice_pct"] = (
            round((row["total_mentions"] / total_mentions_all) * 100.0, 2)
            if total_mentions_all > 0
            else 0.0
        )

    return {
        "comparison": sorted(rows, key=lambda r: r["total_mentions"], reverse=True),
        "total_mentions_pool": total_mentions_all,
        "limitations": (
            "Share of Voice is calculated strictly from records currently ingested in this organization's "
            "workspace. Missing engagement metrics are reported as null rather than zero."
        ),
    }
