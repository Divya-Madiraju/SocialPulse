"""Authentication, RBAC, MFA, organization, user, and audit services."""

import re
from typing import Any

from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.core.constants import RoleName
from backend.app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
)
from backend.app.core.security import (
    build_otpauth_uri,
    create_access_token,
    create_refresh_token,
    decode_token,
    decrypt_secret,
    encrypt_secret,
    generate_mfa_secret,
    hash_password,
    hash_token,
    verify_password,
    verify_totp_code,
)
from backend.app.models.base import utc_now
from backend.app.models.identity import Organization, User
from backend.app.repositories.identity import IdentityRepository
from backend.app.schemas.identity import (
    AuthResponse,
    LoginRequest,
    OrganizationCreate,
    OrganizationOut,
    OrganizationUpdate,
    RegisterRequest,
    RoleOut,
    TokenPair,
    UserCreate,
    UserOut,
    UserUpdate,
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "organization"


def user_permissions(user: User) -> list[str]:
    """Extract sorted RBAC permission codes from a loaded User."""
    if not user.role:
        return []
    return sorted({rp.permission.code for rp in user.role.permissions if rp.permission})


def has_permission(permissions: list[str], required: str) -> bool:
    """Return True if the permission list satisfies the required permission."""
    return "*" in permissions or required in permissions


def to_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        organization_id=user.organization_id,
        role=user.role.name if user.role else RoleName.VIEWER.value,
        permissions=user_permissions(user),
        is_active=user.is_active,
        is_verified=user.is_verified,
        mfa_enabled=user.mfa_enabled,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


class AuthService:
    """Handles user registration, login, MFA, refresh-token rotation, and tenant RBAC."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = IdentityRepository(db)
        self.settings = get_settings()

    def _issue_tokens(
        self,
        user: User,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenPair:
        perms = user_permissions(user)
        access = create_access_token(
            subject=user.id,
            organization_id=user.organization_id,
            role=user.role.name,
            permissions=perms,
        )
        refresh, jti, expires_at = create_refresh_token(
            subject=user.id,
            organization_id=user.organization_id,
        )
        self.repo.store_refresh_token(
            user_id=user.id,
            jti=jti,
            token_hash=hash_token(refresh),
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        return TokenPair(
            access_token=access,
            refresh_token=refresh,
            expires_in=self.settings.access_token_expire_minutes * 60,
        )

    def _unique_slug(self, base_name: str) -> str:
        base = _slugify(base_name)
        candidate = base
        suffix = 1
        while self.repo.get_org_by_slug(candidate) is not None:
            suffix += 1
            candidate = f"{base}-{suffix}"
        return candidate

    def register(
        self,
        payload: RegisterRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
        request_id: str | None = None,
    ) -> AuthResponse:
        self.repo.ensure_default_roles()
        if self.repo.get_user_by_email(payload.email):
            raise ConflictError("An account with this email already exists.")

        org_name = payload.organization_name or f"{payload.full_name}'s Workspace"
        org = self.repo.create_org(
            name=org_name,
            slug=self._unique_slug(org_name),
            industry=payload.industry,
            retention_days=self.settings.default_retention_days,
        )
        role = self.repo.get_role_by_name(RoleName.ORG_ADMIN)
        if not role:
            raise NotFoundError("Default org_admin role not found.")

        user = self.repo.create_user(
            email=payload.email,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role_id=role.id,
            organization_id=org.id,
        )
        user.last_login_at = utc_now()
        loaded = self.repo.get_user_by_id(user.id)
        assert loaded is not None
        tokens = self._issue_tokens(loaded, user_agent=user_agent, ip_address=ip_address)
        self.repo.record_audit_log(
            action="auth.register",
            resource_type="user",
            resource_id=loaded.id,
            organization_id=org.id,
            actor_user_id=loaded.id,
            ip_address=ip_address,
            request_id=request_id,
            details_json={"email": loaded.email, "org_slug": org.slug},
        )
        self.db.commit()
        return AuthResponse(
            user=to_user_out(loaded),
            tokens=tokens,
            organization=OrganizationOut.model_validate(org),
        )

    def login(
        self,
        payload: LoginRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
        request_id: str | None = None,
    ) -> AuthResponse:
        user = self.repo.get_user_by_email(payload.email)
        if not user or not verify_password(payload.password, user.password_hash):
            raise AuthenticationError("Invalid email or password.")
        if not user.is_active:
            raise AuthenticationError("This account has been deactivated.")

        if user.mfa_enabled:
            if not payload.mfa_code:
                raise AuthenticationError("MFA verification code required.", error_code="mfa_required")
            if not user.mfa_secret_encrypted:
                raise AuthenticationError("MFA configuration invalid.")
            secret = decrypt_secret(user.mfa_secret_encrypted)
            if not verify_totp_code(secret, payload.mfa_code):
                raise AuthenticationError("Invalid MFA verification code.", error_code="mfa_invalid")

        user.last_login_at = utc_now()
        tokens = self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)
        self.repo.record_audit_log(
            action="auth.login",
            resource_type="user",
            resource_id=user.id,
            organization_id=user.organization_id,
            actor_user_id=user.id,
            ip_address=ip_address,
            request_id=request_id,
        )
        self.db.commit()
        org = OrganizationOut.model_validate(user.organization) if user.organization else None
        return AuthResponse(user=to_user_out(user), tokens=tokens, organization=org)

    def refresh(
        self,
        refresh_token: str,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenPair:
        payload = decode_token(refresh_token, expected_type="refresh")
        jti = payload.get("jti", "")
        record = self.repo.get_refresh_token_by_jti(jti)
        if not record or record.token_hash != hash_token(refresh_token):
            raise AuthenticationError("Refresh token not recognized.", error_code="token_invalid")
        if record.revoked_at is not None:
            raise AuthenticationError("Refresh token has been revoked.", error_code="token_revoked")
        expires_at = record.expires_at
        if expires_at.tzinfo is None:
            from datetime import UTC

            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at < utc_now():
            raise AuthenticationError("Refresh token has expired.", error_code="token_expired")

        user = self.repo.get_user_by_id(record.user_id)
        if not user or not user.is_active:
            raise AuthenticationError("Account is unavailable.")

        new_tokens = self._issue_tokens(user, user_agent=user_agent, ip_address=ip_address)
        new_payload = decode_token(new_tokens.refresh_token, expected_type="refresh")
        record.revoked_at = utc_now()
        record.replaced_by_jti = new_payload.get("jti")
        self.db.commit()
        return new_tokens

    def logout(self, refresh_token: str, *, actor_user_id: str | None = None) -> None:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
        except AuthenticationError:
            return
        record = self.repo.get_refresh_token_by_jti(payload.get("jti", ""))
        if record and record.revoked_at is None:
            record.revoked_at = utc_now()
            self.repo.record_audit_log(
                action="auth.logout",
                resource_type="user",
                resource_id=actor_user_id or record.user_id,
                actor_user_id=actor_user_id or record.user_id,
            )
            self.db.commit()

    def setup_mfa(self, user: User) -> tuple[str, str]:
        secret = generate_mfa_secret()
        user.mfa_secret_encrypted = encrypt_secret(secret)
        user.mfa_enabled = False
        self.db.commit()
        return secret, build_otpauth_uri(secret, user.email)

    def enable_mfa(self, user: User, code: str) -> bool:
        if not user.mfa_secret_encrypted:
            raise NotFoundError("MFA setup has not been initiated.")
        secret = decrypt_secret(user.mfa_secret_encrypted)
        if not verify_totp_code(secret, code):
            raise AuthenticationError("Invalid MFA verification code.", error_code="mfa_invalid")
        user.mfa_enabled = True
        self.repo.record_audit_log(
            action="auth.mfa_enabled",
            resource_type="user",
            resource_id=user.id,
            organization_id=user.organization_id,
            actor_user_id=user.id,
        )
        self.db.commit()
        return True

    def disable_mfa(self, user: User, code: str) -> bool:
        if not user.mfa_enabled or not user.mfa_secret_encrypted:
            return True
        secret = decrypt_secret(user.mfa_secret_encrypted)
        if not verify_totp_code(secret, code):
            raise AuthenticationError("Invalid MFA verification code.", error_code="mfa_invalid")
        user.mfa_enabled = False
        user.mfa_secret_encrypted = None
        self.repo.record_audit_log(
            action="auth.mfa_disabled",
            resource_type="user",
            resource_id=user.id,
            organization_id=user.organization_id,
            actor_user_id=user.id,
        )
        self.db.commit()
        return True


class OrganizationService:
    """Manages organizations, org members, roles, and audit logs."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = IdentityRepository(db)

    def get_current_org(self, user: User) -> Organization:
        if not user.organization_id:
            raise NotFoundError("User is not assigned to an organization.")
        org = self.repo.get_org_by_id(user.organization_id)
        if not org:
            raise NotFoundError("Organization not found.")
        return org

    def create_org(self, payload: OrganizationCreate, actor: User) -> Organization:
        slug = _slugify(payload.slug or payload.name)
        if self.repo.get_org_by_slug(slug):
            raise ConflictError("Organization slug already exists.")
        org = self.repo.create_org(
            name=payload.name,
            slug=slug,
            industry=payload.industry,
            retention_days=payload.retention_days,
        )
        self.repo.record_audit_log(
            action="org.create",
            resource_type="organization",
            resource_id=org.id,
            organization_id=org.id,
            actor_user_id=actor.id,
            details_json={"name": org.name, "slug": org.slug},
        )
        self.db.commit()
        return org

    def update_org(self, org_id: str, payload: OrganizationUpdate, actor: User) -> Organization:
        if actor.organization_id != org_id and actor.role.name != RoleName.SUPER_ADMIN.value:
            raise AuthorizationError("Cannot modify another organization.")
        org = self.repo.get_org_by_id(org_id)
        if not org:
            raise NotFoundError("Organization not found.")
        if payload.name is not None:
            org.name = payload.name
        if payload.industry is not None:
            org.industry = payload.industry
        if payload.retention_days is not None:
            org.retention_days = payload.retention_days
        if payload.settings_json is not None:
            org.settings_json = {**org.settings_json, **payload.settings_json}
        self.repo.record_audit_log(
            action="org.update",
            resource_type="organization",
            resource_id=org.id,
            organization_id=org.id,
            actor_user_id=actor.id,
        )
        self.db.commit()
        return org

    def list_users(self, org_id: str) -> list[UserOut]:
        return [to_user_out(u) for u in self.repo.list_org_users(org_id)]

    def create_user(self, org_id: str, payload: UserCreate, actor: User) -> UserOut:
        self.repo.ensure_default_roles()
        if self.repo.get_user_by_email(payload.email):
            raise ConflictError("Email is already registered.")
        role = self.repo.get_role_by_name(payload.role_name)
        if not role:
            raise NotFoundError(f"Role '{payload.role_name}' does not exist.")
        if role.name == RoleName.SUPER_ADMIN.value and actor.role.name != RoleName.SUPER_ADMIN.value:
            raise AuthorizationError("Only super_admin can assign the super_admin role.")

        user = self.repo.create_user(
            email=payload.email,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            role_id=role.id,
            organization_id=org_id,
        )
        loaded = self.repo.get_user_by_id(user.id)
        assert loaded is not None
        self.repo.record_audit_log(
            action="user.create",
            resource_type="user",
            resource_id=loaded.id,
            organization_id=org_id,
            actor_user_id=actor.id,
            details_json={"email": loaded.email, "role": role.name},
        )
        self.db.commit()
        return to_user_out(loaded)

    def update_user(self, org_id: str, user_id: str, payload: UserUpdate, actor: User) -> UserOut:
        user = self.repo.get_user_by_id(user_id)
        if not user or user.organization_id != org_id:
            raise NotFoundError("User not found in organization.")
        if payload.full_name is not None:
            user.full_name = payload.full_name
        if payload.is_active is not None:
            user.is_active = payload.is_active
        if payload.role_name is not None:
            role = self.repo.get_role_by_name(payload.role_name)
            if not role:
                raise NotFoundError(f"Role '{payload.role_name}' does not exist.")
            if (
                role.name == RoleName.SUPER_ADMIN.value
                and actor.role.name != RoleName.SUPER_ADMIN.value
            ):
                raise AuthorizationError("Only super_admin can assign the super_admin role.")
            user.role_id = role.id
        self.repo.record_audit_log(
            action="user.update",
            resource_type="user",
            resource_id=user.id,
            organization_id=org_id,
            actor_user_id=actor.id,
        )
        self.db.commit()
        reloaded = self.repo.get_user_by_id(user.id)
        assert reloaded is not None
        return to_user_out(reloaded)

    def list_roles(self) -> list[RoleOut]:
        self.repo.ensure_default_roles()
        result: list[RoleOut] = []
        for role in self.repo.list_roles():
            perms = sorted({rp.permission.code for rp in role.permissions if rp.permission})
            result.append(
                RoleOut(id=role.id, name=role.name, description=role.description, permissions=perms)
            )
        return result

    def list_audit_logs(
        self, org_id: str, limit: int = 100, offset: int = 0, action: str | None = None
    ) -> dict[str, Any]:
        items, total = self.repo.list_audit_logs(
            organization_id=org_id, limit=limit, offset=offset, action=action
        )
        return {"items": items, "total": total, "limit": limit, "offset": offset}
