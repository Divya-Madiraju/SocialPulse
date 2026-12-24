"""Security hardening tests: headers, token confusion prevention, cross-tenant isolation, and upload safety."""

from fastapi.testclient import TestClient

from backend.app.core.security import decode_token
from backend.tests.conftest import auth_headers, register_and_login


def test_security_headers_and_token_type_confusion(client: TestClient) -> None:
    auth = register_and_login(client, email="sec@orga.io", organization_name="Sec Org A")
    access = auth["tokens"]["access_token"]
    refresh = auth["tokens"]["refresh_token"]

    # Refresh token must NOT be accepted as an access token
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {refresh}"})
    assert resp.status_code == 401

    # Valid access token passes and returns hardened headers
    ok = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert ok.status_code == 200
    assert ok.headers["X-Content-Type-Options"] == "nosniff"
    assert ok.headers["X-Frame-Options"] == "DENY"
    assert ok.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "X-Request-ID" in ok.headers

    # Decoding refresh as access raises
    try:
        decode_token(refresh, expected_type="access")
        raise AssertionError("Should reject token type mismatch")
    except Exception as exc:
        assert "token_type_mismatch" in getattr(exc, "error_code", "")


def test_cross_tenant_isolation_on_brands_and_reports(client: TestClient) -> None:
    org_a = register_and_login(client, email="owner@alpha.io", organization_name="Alpha")
    org_b = register_and_login(client, email="owner@beta.io", organization_name="Beta")

    # Alpha creates a brand and a report
    b = client.post(
        "/api/v1/brands",
        headers=auth_headers(org_a),
        json={"name": "AlphaSecretBrand", "keywords": ["AlphaSecret"]},
    )
    assert b.status_code == 201
    brand_id = b.json()["id"]

    r = client.post(
        "/api/v1/reports",
        headers=auth_headers(org_a),
        json={"title": "Alpha Confidential Report", "report_type": "executive", "report_format": "json"},
    )
    assert r.status_code == 201
    report_id = r.json()["id"]

    # Beta cannot see, delete, or download Alpha's resources
    assert client.get("/api/v1/brands", headers=auth_headers(org_b)).json() == []
    assert client.delete(f"/api/v1/brands/{brand_id}", headers=auth_headers(org_b)).status_code == 404
    assert client.get(f"/api/v1/reports/{report_id}/download", headers=auth_headers(org_b)).status_code == 404


def test_upload_path_traversal_filename_sanitized(client: TestClient) -> None:
    auth = register_and_login(client, email="upload@alpha.io", organization_name="Upload Org")
    csv_bytes = b"text\nSafe sanitized upload record\n"
    resp = client.post(
        "/api/v1/imports/upload",
        headers=auth_headers(auth),
        files={"file": ("../../etc/passwd.csv", csv_bytes, "text/csv")},
        data={"source_name": "Sanitized Upload", "is_synthetic": "true"},
    )
    assert resp.status_code == 200
    hist = client.get("/api/v1/imports/history", headers=auth_headers(auth)).json()
    assert hist[0]["filename"] == "passwd.csv"
    assert ".." not in hist[0]["filename"]
