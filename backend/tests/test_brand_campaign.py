"""Tests for brand monitoring, competitor SoV, engagement missing-vs-zero, campaigns, audience, and alerts."""

from pathlib import Path

from fastapi.testclient import TestClient

from analytics.engagement import analyze_engagement
from backend.tests.conftest import auth_headers, register_and_login


def test_engagement_distinguishes_missing_from_zero() -> None:
    res = analyze_engagement(
        [
            {"source_type": "news", "published_at": "2026-12-10", "engagement": {"likes": None, "comments": None, "shares": None, "views": None}},
            {"source_type": "reddit", "published_at": "2026-12-11", "engagement": {"likes": 0, "comments": 4, "shares": None, "views": 100}},
        ]
    )
    assert res["totals"]["likes"] == 0  # explicit 0 preserved
    assert res["totals"]["shares"] is None  # missing stays None
    assert res["overall_engagement_rate_pct"] == 4.0


def test_brands_competitors_campaigns_and_alerts_api(client: TestClient) -> None:
    auth = register_and_login(client, email="brand@socialpulse.io")
    headers = auth_headers(auth)

    sample = Path("datasets/synthetic_social_posts.csv").read_bytes()
    client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample, "text/csv")},
        data={"source_name": "Brand Sample", "is_synthetic": "true"},
    )
    client.post("/api/v1/nlp/run-batch", headers=headers, json={})

    # Create Brand + Competitor
    b = client.post(
        "/api/v1/brands",
        headers=headers,
        json={"name": "NovaCloud", "keywords": ["NovaCloud"], "hashtags": ["novacloud"]},
    )
    assert b.status_code == 201
    c = client.post(
        "/api/v1/competitors",
        headers=headers,
        json={"name": "PulsePro", "keywords": ["PulsePro"], "hashtags": ["pulsepro"]},
    )
    assert c.status_code == 201

    sov = client.get("/api/v1/competitors/share-of-voice", headers=headers)
    assert sov.status_code == 200
    assert sov.json()["total_mentions_pool"] > 0
    assert sum(r["share_of_voice_pct"] for r in sov.json()["comparison"]) > 99.0

    # Campaign
    camp = client.post(
        "/api/v1/campaigns",
        headers=headers,
        json={
            "name": "WinterPulse26 Launch",
            "keywords": ["WinterPulse26"],
            "hashtags": ["winterpulse26"],
            "budget_usd": 1200,
        },
    )
    assert camp.status_code == 201
    camps = client.get("/api/v1/campaigns", headers=headers)
    assert camps.status_code == 200
    assert camps.json()[0]["metrics"]["total_mentions"] >= 3

    # Engagement + Audience
    assert client.get("/api/v1/engagement/overview", headers=headers).status_code == 200
    aud = client.get("/api/v1/audience/interests", headers=headers)
    assert aud.status_code == 200
    assert len(aud.json()["interests"]) > 0

    # Alert rule evaluation
    rule = client.post(
        "/api/v1/alerts/rules",
        headers=headers,
        json={"name": "PulsePro Negative Spike", "rule_type": "negative_spike", "keywords": ["PulsePro"], "threshold_value": 25, "severity": "warning"},
    )
    assert rule.status_code == 201
    ev = client.post("/api/v1/alerts/evaluate", headers=headers)
    assert ev.status_code == 200
    assert ev.json()["triggered_count"] >= 1
