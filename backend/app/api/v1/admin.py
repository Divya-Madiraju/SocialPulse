"""Organization, user, role, and audit-log administration endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, require_org_id, require_permission
from backend.app.core.database import get_db
from backend.app.models.identity import User
from backend.app.schemas.identity import (
    AuditLogOut,
    OrganizationCreate,
    OrganizationOut,
    OrganizationUpdate,
    RoleOut,
    UserCreate,
    UserOut,
    UserUpdate,
)
from backend.app.services.identity import OrganizationService

orgs_router = APIRouter(prefix="/orgs", tags=["Organizations"])
users_router = APIRouter(prefix="/users", tags=["Users"])
roles_router = APIRouter(prefix="/roles", tags=["Roles"])
audit_router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@orgs_router.get("/current", response_model=OrganizationOut)
def get_current_organization(
    current_user: User = Depends(require_permission("org:read")),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    org = OrganizationService(db).get_current_org(current_user)
    return OrganizationOut.model_validate(org)


@orgs_router.post("", response_model=OrganizationOut, status_code=201)
def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(require_permission("org:write")),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    org = OrganizationService(db).create_org(payload, actor=current_user)
    return OrganizationOut.model_validate(org)


@orgs_router.patch("/{org_id}", response_model=OrganizationOut)
def update_organization(
    org_id: str,
    payload: OrganizationUpdate,
    current_user: User = Depends(require_permission("org:write")),
    db: Session = Depends(get_db),
) -> OrganizationOut:
    org = OrganizationService(db).update_org(org_id, payload, actor=current_user)
    return OrganizationOut.model_validate(org)


@users_router.get("", response_model=list[UserOut])
def list_users(
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    return OrganizationService(db).list_users(org_id)


@users_router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
) -> UserOut:
    return OrganizationService(db).create_user(org_id, payload, actor=current_user)


@users_router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: str,
    payload: UserUpdate,
    org_id: str = Depends(require_org_id),
    current_user: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
) -> UserOut:
    return OrganizationService(db).update_user(org_id, user_id, payload, actor=current_user)


@roles_router.get("", response_model=list[RoleOut])
def list_roles(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RoleOut]:
    return OrganizationService(db).list_roles()


@audit_router.get("")
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None),
    org_id: str = Depends(require_org_id),
    _: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    data = OrganizationService(db).list_audit_logs(
        org_id=org_id, limit=limit, offset=offset, action=action
    )
    data["items"] = [AuditLogOut.model_validate(item) for item in data["items"]]
    return data
