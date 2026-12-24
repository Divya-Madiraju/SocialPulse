# Security, Privacy & Data Ethics

## Security Controls

- **Authentication**: bcrypt password hashing (12 rounds), signed JWT access tokens (`30m`), SHA-256 hashed refresh tokens with atomic rotation and reuse detection.
- **Multi-Factor Authentication**: RFC 6238 TOTP MFA secrets encrypted at rest with Fernet.
- **Authorization & Tenant Isolation**: 6 RBAC roles (`super_admin`, `org_admin`, `analyst`, `brand_manager`, `researcher`, `viewer`) enforced per endpoint alongside `organization_id` tenant scoping on every query.
- **HTTP Hardening**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `X-Request-ID`, and sliding-window per-client rate limiting.
- **Upload Security**: Extension allowlist (`.csv`, `.json`, `.txt`), 25 MB size ceiling, filename sanitization (`Path.name`), and SHA-256 checksum logging.
- **Secret Handling**: Connector credentials encrypted using Fernet before storage; no external API secrets exposed in frontend code.

## Privacy & Platform Compliance

- SocialPulse only supports **authorized public data access** (OAuth Reddit API, YouTube Data API v3, public RSS/news feeds, and user-uploaded datasets).
- No scraping of private accounts, bypassing authentication, or circumventing anti-bot protections.
- Individual usernames are omitted by default in Reddit/YouTube connectors.
- Retention policies and per-record deletion workflows support data minimization and erasure requests.
- Analytics operate on aggregate public discussions without inferring sensitive personal attributes.
