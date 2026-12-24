# SocialPulse REST API Reference

Base URL: `/api/v1` · Interactive OpenAPI Docs: `/api/docs` · ReDoc: `/api/redoc`

## Authentication Flow

1. `POST /auth/register` — Creates an isolated organization workspace and assigns the creator `org_admin`.
2. `POST /auth/login` — Issues a short-lived JWT access token (`30m`) and rotated refresh token (`7d`). Supports optional TOTP `mfa_code`.
3. `POST /auth/refresh` — Atomically revokes the presented refresh token and issues a new token pair (reuse is rejected with `401`).
4. `POST /auth/logout` — Revokes the refresh token.
5. `POST /auth/mfa/setup`, `/auth/mfa/enable`, `/auth/mfa/disable` — TOTP RFC 6238 multi-factor authentication lifecycle.

Send `Authorization: Bearer <access_token>` on all protected requests.

## Endpoint Groups

| Group | Prefix | Key Operations |
|---|---|---|
| Health | `/health` | Service liveness & live DB connectivity check |
| Admin | `/orgs`, `/users`, `/roles`, `/audit-logs` | Org profile, user management, RBAC roles, audit trail |
| Data Sources | `/sources`, `/imports`, `/jobs`, `/content`, `/retention` | Connector registry, CSV/JSON/TXT upload, manual import, Data Explorer, retention/purge |
| NLP Engine | `/nlp`, `/sentiment`, `/emotions`, `/keywords`, `/hashtags`, `/entities`, `/summaries` | Single/batch NLP, sentiment & emotion dashboards, model comparison, NER, traceable summaries |
| Trends & Topics | `/trends`, `/topics`, `/viral` | Emerging vs popular trends, NMF/LDA discovery, analyst rename, K-Means/DBSCAN clustering, viral spikes |
| Brand & Campaign | `/brands`, `/competitors`, `/campaigns`, `/engagement`, `/audience`, `/alerts` | Brand CRUD, Share of Voice, campaigns, null-aware engagement, audience interests, crisis/alert rules |
| AI/ML & Safety | `/models`, `/predictions`, `/anomalies`, `/spam`, `/toxicity`, `/pipeline` | Model registry/training, trend forecasts, Z-score + Isolation Forest anomalies, spam/toxicity review, async runner |
| BI & Reporting | `/dashboard`, `/kpis`, `/reports`, `/quality` | Executive dashboard, custom KPI builder, PDF/XLSX/CSV/JSON report generation & downloads, data quality metrics |

## Error Envelope

Domain errors return structured JSON:
```json
{
  "error_code": "permission_denied",
  "message": "Missing required permission: 'audit:read'.",
  "details": {}
}
```
