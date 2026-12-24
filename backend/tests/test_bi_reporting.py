"""Tests for executive BI dashboard, custom KPIs, PDF/XLSX/CSV/JSON report exports, cache, and quality."""

from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.core.cache import CacheClient
from backend.tests.conftest import auth_headers, register_and_login


def test_cache_fallback_ttl_and_scoping() -> None:
    cache = CacheClient()
    key = cache.scoped_key("org-1", "dashboard", "overview")
    cache.set(key, {"total": 42}, ttl_seconds=60)
    assert cache.get(key) == {"total": 42}
    cache.invalidate_prefix("sp:org-1:")
    assert cache.get(key) is None


def test_dashboard_kpis_reports_and_quality_api(client: TestClient) -> None:
    auth = register_and_login(client, email="bi@socialpulse.io")
    headers = auth_headers(auth)

    sample = Path("datasets/synthetic_social_posts.csv").read_bytes()
    client.post(
        "/api/v1/imports/upload",
        headers=headers,
        files={"file": ("synthetic_social_posts.csv", sample, "text/csv")},
        data={"source_name": "BI Synthetic", "is_synthetic": "true"},
    )
    client.post("/api/v1/nlp/run-batch", headers=headers, json={})

    dash = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_records"] == 25
    assert dash.json()["contains_synthetic_data"] is True

    # Custom KPI
    kpi = client.post(
        "/api/v1/kpis",
        headers=headers,
        json={"name": "Positive %", "metric_type": "positive_pct", "unit": "%", "target_value": 50},
    )
    assert kpi.status_code == 201
    kpis = client.get("/api/v1/kpis", headers=headers)
    assert kpis.status_code == 200
    assert kpis.json()[0]["current_value"] >= 0

    # Data quality overview
    qual = client.get("/api/v1/quality/overview", headers=headers)
    assert qual.status_code == 200
    assert qual.json()["total_records"] == 25
    assert qual.json()["synthetic_pct"] == 100.0

    # Create and download real PDF, XLSX, CSV, JSON reports
    rep = client.post(
        "/api/v1/reports",
        headers=headers,
        json={"title": "Weekly Executive Digest", "report_type": "executive", "report_format": "pdf"},
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]
    assert "synthetic" in rep.json()["data_notice"].lower()

    pdf = client.get(f"/api/v1/reports/{rep_id}/download?fmt=pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    xlsx = client.get(f"/api/v1/reports/{rep_id}/download?fmt=xlsx", headers=headers)
    assert xlsx.status_code == 200
    assert xlsx.content.startswith(b"PK")  # OOXML zip header

    csv_resp = client.get(f"/api/v1/reports/{rep_id}/download?fmt=csv", headers=headers)
    assert csv_resp.status_code == 200
    assert b"Weekly Executive Digest" in csv_resp.content

    js_resp = client.get(f"/api/v1/reports/{rep_id}/download?fmt=json", headers=headers)
    assert js_resp.status_code == 200
    assert js_resp.json()["title"] == "Weekly Executive Digest"
