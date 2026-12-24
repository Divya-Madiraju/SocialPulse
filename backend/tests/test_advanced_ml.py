"""Tests for ML registry, trend prediction, anomaly detection, spam, toxicity, and background worker."""

import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.workers.runner import BackgroundJobRunner
from backend.tests.conftest import auth_headers, register_and_login
from intelligence.anomaly_detection.detector import detect_social_anomalies
from intelligence.spam_detection.detector import score_spam
from intelligence.spam_detection.toxicity import analyze_toxicity


def test_spam_toxicity_anomaly_and_worker() -> None:
    spam = score_spam("BUY NOW!! 100% free crypto giveaway click here guaranteed profit!!!!")
    assert spam["is_flagged"] is True
    assert spam["spam_probability"] >= 0.45

    clean = score_spam("Reliable analytics uptime across Q4 reporting workflows.")
    assert clean["is_flagged"] is False

    tox = analyze_toxicity("You are an idiot and pathetic loser.")
    assert tox["is_flagged"] is True
    assert tox["primary_category"] == "harassment"

    clean_tox = analyze_toxicity("Great collaboration on our sustainability goals.")
    assert clean_tox["is_flagged"] is False

    records = [
        {"id": f"r{i}", "text": "steady post", "published_at": f"2026-12-0{min(i + 1, 9)}", "sentiment_score": 0.2, "engagement": {"likes": 10}, "hashtags": ["a"]}
        for i in range(9)
    ] + [
        {"id": "spike", "text": "massive spike post", "published_at": "2026-12-10", "sentiment_score": -0.9, "engagement": {"likes": 5000}, "hashtags": ["a", "b", "c"]}
    ]
    anom = detect_social_anomalies(records)
    assert len(anom["anomalies"]) >= 1

    runner = BackgroundJobRunner(max_workers=1)
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise RuntimeError("transient")
        return "recovered"

    state = runner.submit("flaky", flaky, max_retries=2)
    for _ in range(40):
        if state.status in {"completed", "failed"}:
            break
        time.sleep(0.05)
    assert state.status == "completed"
    assert state.result == "recovered"
    assert state.attempts == 2


def test_ml_models_predictions_anomalies_and_safety_api(client: TestClient) -> None:
    auth = register_and_login(client, email="ml@socialpulse.io")
    headers = auth_headers(auth)

    sample = Path("datasets/synthetic_social_posts.csv").read_bytes()
    client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample, "text/csv")},
        data={"source_name": "ML Sample", "is_synthetic": "true"},
    )
    client.post("/api/v1/nlp/run-batch", headers=headers, json={})

    bench = client.post("/api/v1/models/train-benchmark", headers=headers)
    assert bench.status_code == 200
    assert bench.json()["best_model"] in {"lexicon_v1", "logistic_regression", "naive_bayes", "svm"}

    pred = client.post(
        "/api/v1/models/predict",
        headers=headers,
        json={"text": "Amazing reliable dashboard!", "model_key": "logistic_regression"},
    )
    assert pred.status_code == 200
    assert pred.json()["label"] == "positive"

    assert client.get("/api/v1/models", headers=headers).status_code == 200
    assert client.get("/api/v1/predictions/emerging-trends", headers=headers).status_code == 200
    assert client.get("/api/v1/anomalies", headers=headers).status_code == 200

    spam = client.get("/api/v1/spam", headers=headers)
    assert spam.status_code == 200
    assert spam.json()["flagged_count"] >= 1

    tox = client.get("/api/v1/toxicity", headers=headers)
    assert tox.status_code == 200
    assert tox.json()["total_scanned"] == 25
