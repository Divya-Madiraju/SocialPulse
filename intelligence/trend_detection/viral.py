"""Statistical viral content and unusual discussion spike detection."""

from typing import Any

import numpy as np


def detect_viral_content(
    records: list[dict[str, Any]],
    *,
    top_k: int = 10,
) -> list[dict[str, Any]]:
    """Score posts showing unusually high public engagement or discussion velocity.

    Distinguishes missing engagement values from explicit zeroes and avoids asserting
    guaranteed future virality.
    """
    if not records:
        return []

    totals: list[int] = []
    for r in records:
        eng = r.get("engagement") or {}
        present = [int(v) for v in eng.values() if isinstance(v, (int, float))]
        if present:
            likes = int(eng.get("likes") or 0)
            comments = int(eng.get("comments") or 0) * 2
            shares = int(eng.get("shares") or 0) * 3
            views = int(eng.get("views") or 0)
            weighted = likes + comments + shares + int(views * 0.02)
            totals.append(weighted)

    baseline_mean = float(np.mean(totals)) if totals else 0.0
    baseline_std = float(np.std(totals)) if totals else 0.0

    scored: list[dict[str, Any]] = []
    for r in records:
        eng = r.get("engagement") or {}
        present_vals = [int(v) for v in eng.values() if isinstance(v, (int, float))]
        if not present_vals:
            continue
        likes = int(eng.get("likes") or 0)
        comments = int(eng.get("comments") or 0)
        shares = int(eng.get("shares") or 0)
        views = int(eng.get("views") or 0)
        weighted = likes + comments * 2 + shares * 3 + int(views * 0.02)
        z = (weighted - baseline_mean) / baseline_std if baseline_std > 0 else 0.0
        multiplier = round(weighted / max(1.0, baseline_mean), 2) if baseline_mean > 0 else 1.0
        viral_score = round(max(0.0, min(100.0, 50.0 + z * 20.0)), 2)

        if viral_score >= 60 or multiplier >= 1.5:
            scored.append(
                {
                    "raw_content_id": r.get("id"),
                    "label": (r.get("title") or str(r.get("text") or "")[:90]).strip(),
                    "source_type": r.get("source_type"),
                    "viral_score": viral_score,
                    "growth_multiplier": multiplier,
                    "z_score": round(z, 3),
                    "engagement_total": likes + comments + shares,
                    "views": eng.get("views"),
                    "confidence": round(min(0.92, 0.45 + min(0.45, abs(z) * 0.15)), 3),
                    "disclaimer": "Statistical anomaly signal based on collected metrics; not a guarantee of future virality.",
                }
            )

    return sorted(scored, key=lambda x: x["viral_score"], reverse=True)[:top_k]
