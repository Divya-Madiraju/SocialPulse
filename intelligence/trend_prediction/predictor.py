"""Trend forecasting using linear slope, growth acceleration, and supporting indicators."""

from typing import Any

import numpy as np

from intelligence.trend_detection.detector import detect_trends


def predict_emerging_trends(records: list[dict[str, Any]], *, top_k: int = 12) -> dict[str, Any]:
    """Estimate likely emerging trend trajectories without claiming certainty."""
    detected = detect_trends(records, top_k=max(top_k * 2, 20))
    predictions: list[dict[str, Any]] = []
    for item in detected["trends"]:
        early = float(item["early_count"])
        recent = float(item["recent_count"])
        growth = float(item["growth_rate_pct"])
        z = float(item["z_score"])
        div = int(item["source_diversity"])

        # Smooth probability-like score (0..1) from growth velocity, diversity, and z-score
        velocity_term = min(1.0, max(0.0, (growth + 30.0) / 220.0))
        diversity_term = min(1.0, div / 4.0)
        z_term = min(1.0, max(0.0, (z + 0.5) / 3.0))
        prob = round(float(np.clip(0.5 * velocity_term + 0.25 * diversity_term + 0.25 * z_term, 0.05, 0.92)), 3)

        if growth >= 40 or z >= 1.2:
            direction = "rising"
        elif growth <= -30:
            direction = "declining"
        else:
            direction = "stable"

        confidence = round(min(0.88, 0.35 + min(0.4, (early + recent) * 0.04) + (0.1 if div >= 2 else 0.0)), 3)
        predictions.append(
            {
                "term": item["term"],
                "term_type": item["term_type"],
                "predicted_direction": direction,
                "emergence_probability": prob,
                "confidence": confidence,
                "current_mentions": item["mention_count"],
                "growth_rate_pct": growth,
                "supporting_indicators": [
                    f"Recent vs early window: {int(recent)} vs {int(early)}",
                    f"Observed across {div} source type(s)",
                    f"Time-series z-score: {z}",
                ],
            }
        )

    predictions.sort(key=lambda p: p["emergence_probability"], reverse=True)
    return {
        "predictions": predictions[:top_k],
        "disclaimer": (
            "Trend forecasts are statistical estimates derived from historical ingestion windows "
            "and do not guarantee future social activity."
        ),
    }
