"""Tests for authentication, JWT refresh rotation, MFA, RBAC, and tenant isolation."""

from fastapi.testclient import TestClient

from backend.app.core.security import (
    decrypt_secret,
    encrypt_secret,
    generate_current_totp,
    hash_password,
    verify_password,
)
from backend.tests.conftest import auth_headers, register_and_login


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert resp.headers.get("X-Request-ID")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"


def test_password_hashing_and_encryption() -> None:
    hashed = hash_password("SecurePass99!")
    assert hashed != "SecurePass99!"
    assert verify_password("SecurePass99!", hashed)
    assert not verify_password("WrongPass99!", hashed)

    ciphertext = encrypt_secret("reddit-api-secret")
    assert ciphertext != "reddit-api-secret"
    assert decrypt_secret(ciphertext) == "reddit-api-secret"


def test_register_login_me_and_refresh_rotation(client: TestClient) -> None:
    reg = register_and_login(client, email="lead@acme.io", organization_name="Acme Corp")
    assert reg["user"]["role"] == "org_admin"
    assert reg["organization"]["name"] == "Acme Corp"

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "lead@acme.io",
            "full_name": "Duplicate User",
            "password": "StrongPass123!",
        },
    )
    assert dup.status_code == 409

    # /me returns profile
    me = client.get("/api/v1/auth/me", headers=auth_headers(reg))
    assert me.status_code == 200
    assert me.json()["email"] == "lead@acme.io"

    # Login works
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "lead@acme.io", "password": "StrongPass123!"},
    )
    assert login.status_code == 200
    refresh_v1 = login.json()["tokens"]["refresh_token"]

    # Rotate refresh token
    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_v1})
    assert rotated.status_code == 200
    refresh_v2 = rotated.json()["refresh_token"]
    assert refresh_v2 != refresh_v1

    # Reusing revoked refresh token fails
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_v1})
    assert reused.status_code == 401

    # Logout revokes refresh_v2
    out = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_v2})
    assert out.status_code == 204
    after_logout = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_v2})
    assert after_logout.status_code == 401


def test_mfa_setup_enable_login_disable(client: TestClient) -> None:
    reg = register_and_login(client, email="mfa@acme.io")
    headers = auth_headers(reg)

    setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    assert setup.json()["otpauth_uri"].startswith("otpauth://totp/")

    code = generate_current_totp(secret)
    enable = client.post("/api/v1/auth/mfa/enable", json={"code": code}, headers=headers)
    assert enable.status_code == 200
    assert enable.json()["mfa_enabled"] is True

    # Login without MFA code fails
    no_code = client.post("/api/v1/auth/login", json={"email": "mfa@acme.io", "password": "StrongPass123!"})
    assert no_code.status_code == 401
    assert no_code.json()["error_code"] == "mfa_required"

    # Login with valid MFA code succeeds
    with_code = client.post(
        "/api/v1/auth/login",
        json={"email": "mfa@acme.io", "password": "StrongPass123!", "mfa_code": code},
    )
    assert with_code.status_code == 200

    # Disable MFA
    disable = client.post("/api/v1/auth/mfa/disable", json={"code": code}, headers=headers)
    assert disable.status_code == 200
    assert disable.json()["mfa_enabled"] is False


def test_rbac_and_tenant_isolation(client: TestClient) -> None:
    org_a = register_and_login(client, email="a@orga.io", organization_name="Org A")
    org_b = register_and_login(client, email="b@orgb.io", organization_name="Org B")

    # Org A admin invites a viewer
    viewer_resp = client.post(
        "/api/v1/users",
        headers=auth_headers(org_a),
        json={
            "email": "viewer@orga.io",
            "full_name": "Viewer User",
            "password": "StrongPass123!",
            "role_name": "viewer",
        },
    )
    assert viewer_resp.status_code == 201

    viewer_login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@orga.io", "password": "StrongPass123!"},
    )
    viewer_headers = auth_headers(viewer_login.json())

    # Viewer cannot create users or read audit logs
    assert client.post(
        "/api/v1/users",
        headers=viewer_headers,
        json={
            "email": "bad@orga.io",
            "full_name": "Bad User",
            "password": "StrongPass123!",
        },
    ).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=viewer_headers).status_code == 403

    # Tenant isolation: Org B cannot modify Org A
    cross_org = client.patch(
        f"/api/v1/orgs/{org_a['organization']['id']}",
        headers=auth_headers(org_b),
        json={"name": "Hijacked"},
    )
    assert cross_org.status_code == 403

    # Org A audit logs only belong to Org A
    audit_a = client.get("/api/v1/audit-logs", headers=auth_headers(org_a))
    assert audit_a.status_code == 200
    assert audit_a.json()["total"] >= 2
    assert all(
        item["organization_id"] == org_a["organization"]["id"]
        for item in audit_a.json()["items"]
    )
