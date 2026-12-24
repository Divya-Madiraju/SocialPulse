"""Automated keyword, crisis, and negative sentiment alert evaluator."""

from typing import Any


def evaluate_alert_rule(
    *,
    rule_name: str,
    rule_type: str,
    keywords: list[str],
    threshold_value: float,
    severity: str,
    records: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Evaluate a single alert rule against ingested records and return alert payload if triggered."""
    if not records:
        return None

    relevant = records
    if keywords:
        lower_kws = [k.lower().strip() for k in keywords if k.strip()]
        relevant = [
            r for r in records if any(k in str(r.get("text") or "").lower() for k in lower_kws)
        ]

    if not relevant:
        return None

    if rule_type == "keyword":
        if len(relevant) >= threshold_value:
            return {
                "title": f"Keyword Alert: {rule_name}",
                "message": f"Detected {len(relevant)} mentions matching {keywords} (threshold: {threshold_value}).",
                "severity": severity,
                "category": "keyword",
                "metadata": {"match_count": len(relevant), "keywords": keywords},
            }
    elif rule_type in {"negative_spike", "crisis"}:
        neg = sum(1 for r in relevant if str(r.get("sentiment") or "").lower() == "negative")
        neg_pct = round((neg / len(relevant)) * 100.0, 2)
        if neg_pct >= threshold_value and neg >= 2:
            return {
                "title": f"{'Crisis Signal' if rule_type == 'crisis' else 'Negative Sentiment Alert'}: {rule_name}",
                "message": f"Negative sentiment reached {neg_pct}% ({neg}/{len(relevant)} mentions, threshold: {threshold_value}%).",
                "severity": "critical" if rule_type == "crisis" else severity,
                "category": rule_type,
                "metadata": {"negative_count": neg, "total": len(relevant), "negative_pct": neg_pct},
            }
    elif rule_type == "volume" and len(relevant) >= threshold_value:
        return {
            "title": f"Volume Alert: {rule_name}",
            "message": f"Mention volume reached {len(relevant)} records (threshold: {threshold_value}).",
            "severity": severity,
            "category": "volume",
            "metadata": {"volume": len(relevant)},
        }
    return None
