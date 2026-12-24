"""Tests for topic modeling, clustering, evolution, trend scoring, spikes, and viral detection."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.tests.conftest import auth_headers, register_and_login
from intelligence.trend_detection.detector import detect_trends
from intelligence.trend_detection.evolution import analyze_topic_evolution
from intelligence.trend_detection.scorer import compute_popularity_score, compute_trend_score
from intelligence.trend_detection.viral import detect_viral_content
from nlp_engine.topic_modeling.clustering import cluster_documents
from nlp_engine.topic_modeling.lda_nmf import run_topic_modeling


def test_nmf_lda_and_clustering() -> None:
    docs = [
        "Cloud analytics dashboard uptime reliability fast query speed",
        "Cloud infrastructure monitoring reliability zero downtime alerts",
        "Compostable coffee packaging sustainability green eco initiative",
        "Sustainable supply chain green packaging recycling retail",
        "Smartphone battery camera lens photography low light sharpness",
        "Mobile app camera battery life travel review",
    ]
    nmf = run_topic_modeling(docs, method="nmf", n_topics=3)
    assert len(nmf["topics"]) == 3
    assert len(nmf["assignments"]) == 6

    lda = run_topic_modeling(docs, method="lda", n_topics=3)
    assert len(lda["topics"]) == 3

    km = cluster_documents(docs, method="kmeans", n_clusters=3)
    assert len(km["clusters"]) == 3

    db = cluster_documents(docs, method="dbscan", eps=0.95, min_samples=2)
    assert db["method"] == "dbscan"


def test_trend_scoring_evolution_and_viral_detection() -> None:
    pop = compute_popularity_score(mention_count=50, max_mentions=50, source_diversity=4, max_sources=4)
    assert pop == 100.0
    rising = compute_trend_score(
        mention_count=10, max_mentions=50, growth_rate_pct=180, source_diversity=3, max_sources=4
    )
    flat = compute_trend_score(
        mention_count=10, max_mentions=50, growth_rate_pct=-30, source_diversity=1, max_sources=4
    )
    assert rising > flat

    records = [
        {"text": "Legacy cloud topic steady", "source_type": "news", "published_at": "2026-12-01", "hashtags": ["cloud"], "engagement": {"likes": 10}},
        {"text": "Legacy cloud topic steady", "source_type": "news", "published_at": "2026-12-02", "hashtags": ["cloud"], "engagement": {"likes": 12}},
        {"text": "New virallaunch surge now", "source_type": "reddit", "published_at": "2026-12-14", "hashtags": ["virallaunch"], "engagement": {"likes": 500, "comments": 90, "shares": 120}},
        {"text": "New virallaunch breakout discussion", "source_type": "youtube", "published_at": "2026-12-15", "hashtags": ["virallaunch"], "engagement": {"likes": 620, "comments": 110, "shares": 150}},
    ]
    trends = detect_trends(records)
    assert any(t["term"] == "#virallaunch" for t in trends["emerging"] + trends["spiking"])

    evo = analyze_topic_evolution(
        [{"label": "Old", "keywords": ["legacy", "billing"]}, {"label": "Cloud", "keywords": ["cloud", "uptime", "fast"]}],
        [{"label": "Cloud2", "keywords": ["cloud", "uptime", "alerts"]}, {"label": "Fresh", "keywords": ["eco", "coffee"]}],
    )
    types = {e["event_type"] for e in evo}
    assert "new" in types and "persistent" in types and "declining" in types

    viral = detect_viral_content(records)
    assert len(viral) >= 1
    assert viral[0]["viral_score"] >= 60


def test_trends_topics_and_viral_api(client: TestClient) -> None:
    auth = register_and_login(client, email="trends@socialpulse.io")
    headers = auth_headers(auth)

    sample = Path("datasets/synthetic_social_posts.csv").read_bytes()
    client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample, "text/csv")},
        data={"source_name": "Trend Synthetic", "is_synthetic": "true"},
    )
    client.post("/api/v1/nlp/run-batch", headers=headers, json={})

    trends = client.get("/api/v1/trends", headers=headers)
    assert trends.status_code == 200
    assert len(trends.json()["trends"]) > 0

    disc = client.post("/api/v1/topics/discover", headers=headers, json={"method": "nmf", "n_topics": 4})
    assert disc.status_code == 200
    topics = disc.json()["topics"]
    assert len(topics) >= 2

    # Analyst renames auto-generated topic
    renamed = client.patch(
        f"/api/v1/topics/{topics[0]['id']}",
        headers=headers,
        json={"label": "Cloud Reliability & Analytics"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["is_renamed_by_analyst"] is True

    clustered = client.post("/api/v1/topics/cluster", headers=headers, json={"method": "kmeans", "n_clusters": 3})
    assert clustered.status_code == 200
    assert len(clustered.json()["clusters"]) == 3

    viral = client.get("/api/v1/viral", headers=headers)
    assert viral.status_code == 200
    assert len(viral.json()["viral_events"]) >= 1
