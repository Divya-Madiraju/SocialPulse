"""Authentication endpoints: register, login, refresh, logout, profile, and MFA."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.core.database import get_db
from backend.app.core.logging import request_id_ctx
from backend.app.models.identity import User
from backend.app.schemas.identity import (
    AuthResponse,
    LoginRequest,
    MfaSetupResponse,
    MfaVerifyRequest,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UserOut,
)
from backend.app.services.identity import AuthService, to_user_out

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Register a new user and create their isolated organization workspace."""
    service = AuthService(db)
    return service.register(
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
        request_id=request_id_ctx.get("-"),
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Authenticate with email/password (and optional TOTP MFA code)."""
    service = AuthService(db)
    return service.login(
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
        request_id=request_id_ctx.get("-"),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh_tokens(
    payload: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenPair:
    """Rotate a valid refresh token and issue a fresh access/refresh token pair."""
    service = AuthService(db)
    return service.refresh(
        payload.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )


@router.post("/logout", status_code=204)
def logout(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
) -> None:
    """Revoke the provided refresh token."""
    service = AuthService(db)
    service.logout(payload.refresh_token)


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's profile and RBAC permissions."""
    return to_user_out(current_user)


@router.post("/mfa/setup", response_model=MfaSetupResponse)
def setup_mfa(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MfaSetupResponse:
    """Generate a TOTP MFA secret and otpauth provisioning URI."""
    secret, uri = AuthService(db).setup_mfa(current_user)
    return MfaSetupResponse(secret=secret, otpauth_uri=uri)


@router.post("/mfa/enable")
def enable_mfa(
    payload: MfaVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """Verify a TOTP code and enable MFA on the current user's account."""
    enabled = AuthService(db).enable_mfa(current_user, payload.code)
    return {"mfa_enabled": enabled}


@router.post("/mfa/disable")
def disable_mfa(
    payload: MfaVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    """Verify a TOTP code and disable MFA on the current user's account."""
    AuthService(db).disable_mfa(current_user, payload.code)
    return {"mfa_enabled": False}
