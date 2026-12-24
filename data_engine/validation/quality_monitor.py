"""Data quality monitoring computing completeness, freshness, spam, duplicate, and language coverage."""

from collections import Counter
from typing import Any


def compute_data_quality_metrics(
    *,
    raw_records: list[dict[str, Any]],
    total_jobs: int,
    failed_jobs: int,
    total_duplicates_caught: int,
) -> dict[str, Any]:
    if not raw_records:
        return {
            "total_records": 0,
            "completeness_score": 0.0,
            "avg_quality_score": 0.0,
            "spam_candidate_pct": 0.0,
            "synthetic_pct": 0.0,
            "language_coverage": {},
            "source_coverage": {},
            "job_success_rate_pct": 100.0 if total_jobs == 0 else round(((total_jobs - failed_jobs) / total_jobs) * 100, 2),
            "duplicates_prevented": total_duplicates_caught,
        }

    total = len(raw_records)
    with_url = sum(1 for r in raw_records if r.get("source_url"))
    with_cat = sum(1 for r in raw_records if r.get("category"))
    with_region = sum(1 for r in raw_records if r.get("region"))
    spam = sum(1 for r in raw_records if r.get("is_spam_candidate"))
    synth = sum(1 for r in raw_records if r.get("is_synthetic"))
    qual_scores = [float(r.get("quality_score") or 0.0) for r in raw_records]
    langs = Counter(str(r.get("language") or "unknown") for r in raw_records)
    sources = Counter(str(r.get("source_type") or "unknown") for r in raw_records)

    completeness = round(((with_url + with_cat + with_region) / (total * 3)) * 100.0, 2)
    job_rate = 100.0 if total_jobs == 0 else round(((total_jobs - failed_jobs) / total_jobs) * 100.0, 2)

    return {
        "total_records": total,
        "completeness_score": completeness,
        "avg_quality_score": round(sum(qual_scores) / total, 3),
        "spam_candidate_pct": round((spam / total) * 100.0, 2),
        "synthetic_pct": round((synth / total) * 100.0, 2),
        "language_coverage": dict(langs.most_common()),
        "source_coverage": dict(sources.most_common()),
        "job_success_rate_pct": job_rate,
        "duplicates_prevented": total_duplicates_caught,
    }
