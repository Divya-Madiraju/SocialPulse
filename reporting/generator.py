"""Report builder assembling structured analytics snapshots for PDF, Excel, CSV, and JSON export."""

from collections import Counter
from datetime import UTC, datetime
from typing import Any

from intelligence.trend_detection.detector import detect_trends
from reporting.exporters.formats import (
    export_csv_bytes,
    export_json_bytes,
    export_pdf_bytes,
    export_xlsx_bytes,
)


def build_report_payload(
    *,
    title: str,
    report_type: str,
    records: list[dict[str, Any]],
    date_from: str | None = None,
    date_to: str | None = None,
    model_info: str = "lexicon_v1 + TF-IDF ML benchmarks",
) -> dict[str, Any]:
    filtered = records
    if date_from:
        filtered = [r for r in filtered if str(r.get("published_at") or "")[:10] >= date_from[:10]]
    if date_to:
        filtered = [r for r in filtered if str(r.get("published_at") or "")[:10] <= date_to[:10]]

    sent_counts = Counter(str(r.get("sentiment") or "neutral") for r in filtered)
    source_counts = Counter(str(r.get("source_type") or "unknown") for r in filtered)
    synth_count = sum(1 for r in filtered if r.get("is_synthetic"))
    avg_score = (
        round(sum(float(r.get("sentiment_score") or 0.0) for r in filtered) / len(filtered), 4)
        if filtered
        else 0.0
    )
    trends = detect_trends(filtered, top_k=15)

    rows: list[dict[str, Any]] = []
    for src, cnt in source_counts.most_common():
        rows.append({"section": "Sources", "label": src, "value": cnt, "detail": "Collected records"})
    for t in trends["trends"][:12]:
        rows.append(
            {
                "section": "Trends",
                "label": t["term"],
                "value": t["trend_score"],
                "detail": f"status={t['status']}, growth={t['growth_rate_pct']}%, mentions={t['mention_count']}",
            }
        )

    notice = (
        f"Contains {synth_count} synthetic sample record(s) — NOT live social media data."
        if synth_count > 0
        else "Based strictly on ingested organization records."
    )
    return {
        "title": title,
        "report_type": report_type,
        "generated_at": datetime.now(UTC).isoformat(),
        "date_range": {"from": date_from, "to": date_to},
        "model_info": model_info,
        "data_notice": notice,
        "summary_metrics": {
            "total_records": len(filtered),
            "positive_records": sent_counts["positive"],
            "negative_records": sent_counts["negative"],
            "neutral_records": sent_counts["neutral"],
            "avg_sentiment_score": avg_score,
            "synthetic_records": synth_count,
            "unique_sources": len(source_counts),
        },
        "rows": rows,
    }


def render_report(report: dict[str, Any], fmt: str) -> tuple[bytes, str, str]:
    """Return (bytes, media_type, extension) for the requested format."""
    fmt_l = fmt.lower()
    if fmt_l == "pdf":
        return export_pdf_bytes(report), "application/pdf", "pdf"
    if fmt_l in {"xlsx", "excel"}:
        return (
            export_xlsx_bytes(report),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "xlsx",
        )
    if fmt_l == "csv":
        return export_csv_bytes(report), "text/csv; charset=utf-8", "csv"
    return export_json_bytes(report), "application/json", "json"
