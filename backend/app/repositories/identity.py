"""Repositories for organizations, roles, permissions, users, tokens, and audit logs."""

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from backend.app.core.constants import DEFAULT_PERMISSIONS, RoleName
from backend.app.models.identity import (
    AuditLog,
    Organization,
    Permission,
    RefreshToken,
    Role,
    RolePermission,
    User,
)


class IdentityRepository:
    """Data access methods for identity and RBAC models."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_default_roles(self) -> None:
        """Seed system roles and permissions idempotently."""
        existing_perms = {
            p.code: p for p in self.db.scalars(select(Permission)).all()
        }
        all_codes = {code for codes in DEFAULT_PERMISSIONS.values() for code in codes}
        for code in sorted(all_codes):
            if code not in existing_perms:
                perm = Permission(code=code, description=f"Permission for {code}")
                self.db.add(perm)
                self.db.flush()
                existing_perms[code] = perm

        for role_name, perm_codes in DEFAULT_PERMISSIONS.items():
            role = self.db.scalar(select(Role).where(Role.name == role_name.value))
            if not role:
                role = Role(
                    name=role_name.value,
                    description=f"System role: {role_name.value.replace('_', ' ').title()}",
                    is_system=True,
                )
                self.db.add(role)
                self.db.flush()

            linked_ids = set(
                self.db.scalars(
                    select(RolePermission.permission_id).where(RolePermission.role_id == role.id)
                ).all()
            )
            for code in perm_codes:
                perm = existing_perms[code]
                if perm.id not in linked_ids:
                    self.db.add(RolePermission(role_id=role.id, permission_id=perm.id))
        self.db.commit()

    def get_role_by_name(self, name: str | RoleName) -> Role | None:
        role_val = name.value if isinstance(name, RoleName) else name
        stmt = (
            select(Role)
            .options(selectinload(Role.permissions).selectinload(RolePermission.permission))
            .where(Role.name == role_val)
        )
        return self.db.scalar(stmt)

    def list_roles(self) -> list[Role]:
        stmt = (
            select(Role)
            .options(selectinload(Role.permissions).selectinload(RolePermission.permission))
            .order_by(Role.name)
        )
        return list(self.db.scalars(stmt).all())

    def get_org_by_id(self, org_id: str) -> Organization | None:
        return self.db.get(Organization, org_id)

    def get_org_by_slug(self, slug: str) -> Organization | None:
        return self.db.scalar(select(Organization).where(Organization.slug == slug))

    def list_orgs(self) -> list[Organization]:
        return list(self.db.scalars(select(Organization).order_by(Organization.created_at.desc())).all())

    def create_org(
        self,
        *,
        name: str,
        slug: str,
        industry: str | None = None,
        retention_days: int = 365,
    ) -> Organization:
        org = Organization(
            name=name,
            slug=slug,
            industry=industry,
            retention_days=retention_days,
            settings_json={},
        )
        self.db.add(org)
        self.db.flush()
        return org

    def get_user_by_id(self, user_id: str) -> User | None:
        stmt = (
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.permissions)
                .selectinload(RolePermission.permission),
                selectinload(User.organization),
            )
            .where(User.id == user_id)
        )
        return self.db.scalar(stmt)

    def get_user_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.permissions)
                .selectinload(RolePermission.permission),
                selectinload(User.organization),
            )
            .where(func.lower(User.email) == email.lower())
        )
        return self.db.scalar(stmt)

    def list_org_users(self, org_id: str) -> list[User]:
        stmt = (
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.permissions)
                .selectinload(RolePermission.permission)
            )
            .where(User.organization_id == org_id)
            .order_by(User.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def create_user(
        self,
        *,
        email: str,
        full_name: str,
        password_hash: str,
        role_id: str,
        organization_id: str | None,
        is_verified: bool = False,
    ) -> User:
        user = User(
            email=email.lower(),
            full_name=full_name,
            password_hash=password_hash,
            role_id=role_id,
            organization_id=organization_id,
            is_verified=is_verified,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def store_refresh_token(
        self,
        *,
        user_id: str,
        jti: str,
        token_hash: str,
        expires_at: datetime,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> RefreshToken:
        record = RefreshToken(
            user_id=user_id,
            jti=jti,
            token_hash=token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_refresh_token_by_jti(self, jti: str) -> RefreshToken | None:
        return self.db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))

    def record_audit_log(
        self,
        *,
        action: str,
        resource_type: str,
        organization_id: str | None = None,
        actor_user_id: str | None = None,
        resource_id: str | None = None,
        status: str = "success",
        ip_address: str | None = None,
        request_id: str | None = None,
        details_json: dict[str, Any] | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            action=action,
            resource_type=resource_type,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            resource_id=resource_id,
            status=status,
            ip_address=ip_address,
            request_id=request_id,
            details_json=details_json or {},
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_audit_logs(
        self,
        *,
        organization_id: str,
        limit: int = 100,
        offset: int = 0,
        action: str | None = None,
    ) -> tuple[list[AuditLog], int]:
        conditions = [AuditLog.organization_id == organization_id]
        if action:
            conditions.append(AuditLog.action.ilike(f"%{action}%"))

        total = int(
            self.db.scalar(select(func.count(AuditLog.id)).where(*conditions)) or 0
        )
        stmt = (
            select(AuditLog)
            .where(*conditions)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).all()), total
