"""Social anomaly detection using Z-score, moving averages, and Isolation Forest."""

from collections import Counter, defaultdict
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest


def detect_social_anomalies(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Identify unusual mention spikes, sentiment shifts, and engagement outliers."""
    if not records:
        return {"anomalies": [], "daily_series": []}

    daily_counts: Counter[str] = Counter()
    daily_sentiments: dict[str, list[float]] = defaultdict(list)
    daily_eng: dict[str, list[float]] = defaultdict(list)

    for rec in records:
        day = str(rec.get("published_at") or "")[:10]
        if not day:
            continue
        daily_counts[day] += 1
        daily_sentiments[day].append(float(rec.get("sentiment_score") or 0.0))
        eng = rec.get("engagement") or {}
        eng_val = sum(float(v) for v in eng.values() if isinstance(v, (int, float)))
        daily_eng[day].append(eng_val)

    days = sorted(daily_counts.keys())
    counts_arr = np.array([daily_counts[d] for d in days], dtype=float)
    sent_arr = np.array([np.mean(daily_sentiments[d]) for d in days], dtype=float)
    eng_arr = np.array([np.mean(daily_eng[d]) for d in days], dtype=float)

    anomalies: list[dict[str, Any]] = []

    # 1. Z-score volume spikes and sentiment shifts
    if len(days) >= 3:
        c_mean, c_std = float(np.mean(counts_arr)), float(np.std(counts_arr))
        s_mean, s_std = float(np.mean(sent_arr)), float(np.std(sent_arr))
        for i, d in enumerate(days):
            if c_std > 0:
                z = (counts_arr[i] - c_mean) / c_std
                if abs(z) >= 1.5:
                    anomalies.append(
                        {
                            "anomaly_type": "volume_spike" if z > 0 else "volume_drop",
                            "method": "z_score",
                            "label": f"{d}: mention count {int(counts_arr[i])} (mean {c_mean:.1f})",
                            "score": round(float(z), 3),
                            "severity": "critical" if abs(z) >= 2.3 else "warning",
                            "details": {"date": d, "count": int(counts_arr[i]), "baseline_mean": round(c_mean, 2)},
                        }
                    )
            if s_std > 0:
                zs = (sent_arr[i] - s_mean) / s_std
                if abs(zs) >= 1.5:
                    anomalies.append(
                        {
                            "anomaly_type": "sentiment_shift",
                            "method": "z_score",
                            "label": f"{d}: sentiment shifted to {sent_arr[i]:+.2f} (mean {s_mean:+.2f})",
                            "score": round(float(zs), 3),
                            "severity": "critical" if zs <= -2.0 else "warning",
                            "details": {"date": d, "avg_sentiment": round(float(sent_arr[i]), 3), "baseline_mean": round(s_mean, 3)},
                        }
                    )

    # 2. Isolation Forest multivariate outliers across records (word count, sentiment, engagement)
    if len(records) >= 8:
        features = []
        for rec in records:
            txt = str(rec.get("text") or "")
            eng = rec.get("engagement") or {}
            total_eng = sum(float(v) for v in eng.values() if isinstance(v, (int, float)))
            features.append([len(txt.split()), float(rec.get("sentiment_score") or 0.0), total_eng, len(rec.get("hashtags") or [])])
        X = np.array(features, dtype=float)
        iso = IsolationForest(contamination=min(0.15, max(0.05, 2.0 / len(records))), random_state=42)
        preds = iso.fit_predict(X)
        scores = iso.decision_function(X)
        for idx, pred in enumerate(preds):
            if pred == -1:
                rec = records[idx]
                anomalies.append(
                    {
                        "anomaly_type": "engagement_outlier",
                        "method": "isolation_forest",
                        "label": (rec.get("title") or str(rec.get("text") or "")[:80]).strip(),
                        "score": round(float(-scores[idx]), 4),
                        "severity": "warning",
                        "details": {"raw_content_id": rec.get("id"), "source_type": rec.get("source_type"), "features": features[idx]},
                    }
                )

    daily_series = [
        {
            "date": d,
            "count": int(counts_arr[i]),
            "avg_sentiment": round(float(sent_arr[i]), 4),
            "avg_engagement": round(float(eng_arr[i]), 2),
        }
        for i, d in enumerate(days)
    ]
    return {"anomalies": sorted(anomalies, key=lambda a: abs(a["score"]), reverse=True), "daily_series": daily_series}
