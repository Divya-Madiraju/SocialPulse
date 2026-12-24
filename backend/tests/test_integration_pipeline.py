"""Full end-to-end backend integration test validating the entire SocialPulse lifecycle."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.tests.conftest import auth_headers, register_and_login


def test_complete_socialpulse_end_to_end_pipeline(client: TestClient) -> None:
    # 1. Register & verify org + auth
    auth = register_and_login(
        client,
        email="architect@socialpulse.io",
        full_name="Principal Architect",
        organization_name="Enterprise Test Org",
    )
    headers = auth_headers(auth)

    # 2. Configure data source & upload synthetic public dataset
    src = client.post(
        "/api/v1/sources",
        headers=headers,
        json={"name": "E2E Synthetic Stream", "source_type": "synthetic_sandbox", "is_synthetic": True},
    )
    assert src.status_code == 201
    source_id = src.json()["id"]

    sample_csv = Path("datasets/synthetic_social_posts.csv").read_bytes()
    upload = client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample_csv, "text/csv")},
        data={"source_id": source_id, "source_name": "E2E Synthetic Stream", "is_synthetic": "true"},
    )
    assert upload.status_code == 200
    assert upload.json()["accepted"] == 25

    # 3. Run full NLP enrichment
    nlp_res = client.post("/api/v1/nlp/run-batch", headers=headers, json={"target_terms": ["NovaCloud", "PulsePro"]})
    assert nlp_res.status_code == 200
    assert nlp_res.json()["processed_count"] == 25

    # 4. Run topic modeling, trend detection, viral detection
    assert client.get("/api/v1/trends", headers=headers).status_code == 200
    assert client.post("/api/v1/topics/discover", headers=headers, json={"method": "nmf", "n_topics": 4}).status_code == 200
    assert client.get("/api/v1/viral", headers=headers).status_code == 200

    # 5. Brands, competitors, SoV, campaigns, alerts
    assert client.post("/api/v1/brands", headers=headers, json={"name": "NovaCloud", "keywords": ["NovaCloud"]}).status_code == 201
    assert client.post("/api/v1/competitors", headers=headers, json={"name": "PulsePro", "keywords": ["PulsePro"]}).status_code == 201
    assert client.get("/api/v1/competitors/share-of-voice", headers=headers).json()["total_mentions_pool"] > 0
    assert client.post("/api/v1/campaigns", headers=headers, json={"name": "WinterPulse26", "hashtags": ["winterpulse26"]}).status_code == 201

    # 6. Advanced ML, anomaly, spam, toxicity, summary
    assert client.post("/api/v1/models/train-benchmark", headers=headers).status_code == 200
    assert client.get("/api/v1/anomalies", headers=headers).status_code == 200
    assert client.get("/api/v1/spam", headers=headers).json()["flagged_count"] >= 1
    assert client.post("/api/v1/summaries/generate", headers=headers).json()["record_count"] == 25

    # 7. Executive dashboard + PDF & Excel report export
    dash = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["contains_synthetic_data"] is True

    rep = client.post(
        "/api/v1/reports",
        headers=headers,
        json={"title": "E2E Executive Report", "report_type": "executive", "report_format": "pdf"},
    )
    assert rep.status_code == 201
    rid = rep.json()["id"]
    assert client.get(f"/api/v1/reports/{rid}/download?fmt=pdf", headers=headers).content.startswith(b"%PDF")
    assert client.get(f"/api/v1/reports/{rid}/download?fmt=xlsx", headers=headers).content.startswith(b"PK")

    # 8. Data retention & deletion verification
    first_id = client.get("/api/v1/content?limit=1", headers=headers).json()["items"][0]["id"]
    assert client.delete(f"/api/v1/content/{first_id}", headers=headers).status_code == 204
    assert client.get("/api/v1/dashboard/overview", headers=headers).json()["kpis"]["total_records"] == 24
