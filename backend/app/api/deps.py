"""FastAPI dependencies for authentication, RBAC permissions, and tenant scoping."""

from collections.abc import Callable

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.exceptions import AuthenticationError, AuthorizationError
from backend.app.core.security import decode_token
from backend.app.models.identity import User
from backend.app.repositories.identity import IdentityRepository
from backend.app.services.identity import has_permission, user_permissions


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and validate the authenticated user from the Bearer token."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthenticationError("Missing Bearer authentication token.")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_token(token, expected_type="access")
    user_id = payload["sub"]
    repo = IdentityRepository(db)
    user = repo.get_user_by_id(user_id)
    if not user or not user.is_active:
        raise AuthenticationError("User account not found or deactivated.")
    return user


def require_permission(permission: str) -> Callable[[User], User]:
    """Build a FastAPI dependency enforcing a specific RBAC permission."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        perms = user_permissions(current_user)
        if not has_permission(perms, permission):
            raise AuthorizationError(f"Missing required permission: '{permission}'.")
        return current_user

    return _checker


def require_org_id(current_user: User = Depends(get_current_user)) -> str:
    """Ensure the authenticated user is scoped to an organization tenant."""
    if not current_user.organization_id:
        raise AuthorizationError("User is not assigned to an organization workspace.")
    return current_user.organization_id
