"""Security primitives: password hashing, JWT tokens, MFA TOTP, and credential encryption."""

import base64
import hashlib
import hmac
import secrets
import struct
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AuthenticationError


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt with a random salt."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def hash_token(token: str) -> str:
    """Compute a SHA-256 digest for storing refresh tokens without plaintext exposure."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: str,
    organization_id: str | None,
    role: str,
    permissions: list[str] | None = None,
    expires_minutes: int | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "org_id": organization_id,
        "role": role,
        "perms": permissions or [],
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(
    subject: str,
    organization_id: str | None,
    expires_days: int | None = None,
) -> tuple[str, str, datetime]:
    """Create a signed JWT refresh token returning (token, jti, expires_at)."""
    settings = get_settings()
    now = datetime.now(UTC)
    expire = now + timedelta(days=expires_days or settings.refresh_token_expire_days)
    jti = str(uuid.uuid4())
    payload: dict[str, Any] = {
        "sub": subject,
        "org_id": organization_id,
        "type": "refresh",
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, jti, expire


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    """Decode and validate a JWT token's signature, expiry, and type."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Token has expired.", error_code="token_expired") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token.", error_code="token_invalid") from exc

    if payload.get("type") != expected_type:
        raise AuthenticationError(
            f"Expected {expected_type} token.",
            error_code="token_type_mismatch",
        )
    if not payload.get("sub"):
        raise AuthenticationError("Token is missing subject claim.", error_code="token_invalid")
    return payload


def _derive_fernet_key() -> bytes:
    """Resolve a Fernet key from config or deterministically derive from secret in dev."""
    settings = get_settings()
    if settings.credential_encryption_key:
        raw = settings.credential_encryption_key.encode("utf-8")
        try:
            Fernet(raw)
            return raw
        except ValueError:
            digest = hashlib.sha256(raw).digest()
            return base64.urlsafe_b64encode(digest)
    digest = hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_secret(plaintext: str) -> str:
    """Encrypt connector credentials or sensitive configuration values."""
    fernet = Fernet(_derive_fernet_key())
    return fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt previously encrypted connector credentials."""
    fernet = Fernet(_derive_fernet_key())
    try:
        return fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AuthenticationError("Unable to decrypt stored credential.") from exc


def generate_mfa_secret() -> str:
    """Generate a base32 secret compatible with RFC 6238 authenticator apps."""
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _totp_code(secret: str, timestep: int, digits: int = 6) -> str:
    padded = secret.upper() + "=" * ((8 - len(secret) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    counter = struct.pack(">Q", timestep)
    digest = hmac.new(key, counter, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10**digits)
    return str(code_int).zfill(digits)


def generate_current_totp(secret: str, period: int = 30, at_time: float | None = None) -> str:
    """Compute the current 6-digit TOTP code for a given secret."""
    timestamp = at_time if at_time is not None else time.time()
    return _totp_code(secret, int(timestamp // period))


def verify_totp_code(
    secret: str,
    code: str,
    period: int = 30,
    window: int = 1,
    at_time: float | None = None,
) -> bool:
    """Verify a 6-digit TOTP code allowing +/- window timesteps for clock skew."""
    if not secret or not code or not code.isdigit() or len(code) != 6:
        return False
    timestamp = at_time if at_time is not None else time.time()
    current_step = int(timestamp // period)
    return any(
        hmac.compare_digest(_totp_code(secret, current_step + offset), code)
        for offset in range(-window, window + 1)
    )


def build_otpauth_uri(secret: str, email: str, issuer: str | None = None) -> str:
    """Build an otpauth:// URI suitable for authenticator app QR generation."""
    label = issuer or get_settings().mfa_issuer
    return f"otpauth://totp/{label}:{email}?secret={secret}&issuer={label}&algorithm=SHA1&digits=6&period=30"
