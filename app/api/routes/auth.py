from datetime import datetime, timedelta, timezone
import re
from secrets import token_urlsafe
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import Field
from sqlalchemy import func, select

from app.api.dependencies import ApplicationContainer, get_container
from app.api.schemas.common import ApiModel
from app.core.config import settings
from app.persistence.models import ApiKeyRow, MembershipRow, RevokedTokenRow, TenantRow, UserRow
from app.security.audit import record_audit
from app.security.auth import Principal, current_principal, hash_api_key, hash_password, issue_access_token, verify_password, _principal_from_row, ROLE_PERMISSIONS, require_permission

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class BootstrapRequest(ApiModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=12, max_length=256)
    tenant_name: str = Field(min_length=1, max_length=160)


class LoginRequest(ApiModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=256)
    tenant_id: str | None = None


class ApiKeyRequest(ApiModel):
    name: str = Field(min_length=1, max_length=160)
    expires_days: int = Field(default=settings.auth_api_key_ttl_days, ge=1, le=3650)


@router.get("/audit")
def audit_events(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(require_permission("admin")),
):
    database = _db(request.app.state.container)
    from app.persistence.models import AuditEventRow
    with database.session() as session:
        rows = session.execute(select(AuditEventRow).where(AuditEventRow.tenant_id == principal.tenant_id).order_by(AuditEventRow.created_at.desc()).offset(offset).limit(limit)).scalars().all()
        return {"items": [{"audit_id": row.audit_id, "action": row.action, "outcome": row.outcome, "resource_type": row.resource_type, "resource_id": row.resource_id, "created_at": row.created_at.isoformat(), "correlation_id": row.correlation_id, "metadata": row.metadata_json or {}} for row in rows], "limit": limit, "offset": offset}


def _db(container):
    if container.database is None:
        raise HTTPException(status_code=503, detail="Authentication requires PostgreSQL.")
    return container.database


def _email(value: str) -> str:
    value = value.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise HTTPException(status_code=422, detail="A valid email address is required.")
    return value


@router.post("/bootstrap", status_code=201)
def bootstrap(payload: BootstrapRequest, request: Request, container: ApplicationContainer = Depends(get_container)):
    database = _db(container)
    email = _email(payload.email)
    with database.session() as session:
        if session.scalar(select(func.count()).select_from(UserRow)):
            raise HTTPException(status_code=409, detail="Bootstrap is only available before the first user exists.")
        tenant_id, user_id, now = str(uuid4()), str(uuid4()), datetime.now(timezone.utc)
        slug = re.sub(r"[^a-z0-9]+", "-", payload.tenant_name.lower()).strip("-")[:80] or tenant_id[:8]
        session.add(TenantRow(tenant_id=tenant_id, name=payload.tenant_name.strip(), slug=slug, created_at=now))
        session.add(UserRow(user_id=user_id, email=email, password_hash=hash_password(payload.password), display_name=email.split("@", 1)[0], created_at=now))
        # Flush principals before the membership insert so PostgreSQL enforces
        # the foreign keys deterministically even without ORM relationships.
        session.flush()
        session.add(MembershipRow(user_id=user_id, tenant_id=tenant_id, role="administrator", created_at=now))
    principal = Principal(user_id, email, tenant_id, "administrator", frozenset(ROLE_PERMISSIONS["administrator"]), "jwt")
    record_audit(database, actor_user_id=user_id, tenant_id=tenant_id, action="bootstrap", outcome="success", correlation_id=getattr(request.state, "request_id", None))
    return {"access_token": issue_access_token(principal), "token_type": "bearer", "user_id": user_id, "tenant_id": tenant_id, "role": "administrator"}


@router.post("/login")
def login(payload: LoginRequest, request: Request, container: ApplicationContainer = Depends(get_container)):
    database, email = _db(container), _email(payload.email)
    with database.session() as session:
        user = session.scalar(select(UserRow).where(UserRow.email == email))
        if user is None or not verify_password(payload.password, user.password_hash):
            record_audit(database, action="login", outcome="denied", correlation_id=getattr(request.state, "request_id", None), metadata={"reason": "invalid_credentials"})
            raise HTTPException(status_code=401, detail="Invalid credentials.")
        memberships = session.scalars(select(MembershipRow).where(MembershipRow.user_id == user.user_id)).all()
        membership = next((item for item in memberships if payload.tenant_id is None or item.tenant_id == payload.tenant_id), None)
        if not user.active or membership is None:
            raise HTTPException(status_code=403, detail="User is disabled or has no requested tenant membership.")
        user.last_login_at = datetime.now(timezone.utc)
        principal = _principal_from_row(session, user, membership.tenant_id, "jwt")
    if principal is None:
        raise HTTPException(status_code=403, detail="User or tenant is disabled.")
    record_audit(database, actor_user_id=principal.user_id, tenant_id=principal.tenant_id, action="login", outcome="success", correlation_id=getattr(request.state, "request_id", None))
    return {"access_token": issue_access_token(principal), "token_type": "bearer", "user_id": principal.user_id, "tenant_id": principal.tenant_id, "role": principal.role}


@router.post("/logout")
def logout(request: Request, principal: Principal = Depends(current_principal), container: ApplicationContainer = Depends(get_container)):
    if principal.token_id and principal.auth_type == "jwt":
        with _db(container).session() as session:
            now = datetime.now(timezone.utc)
            session.add(RevokedTokenRow(jti=principal.token_id, user_id=principal.user_id, expires_at=now + timedelta(seconds=settings.auth_access_ttl_seconds), revoked_at=now))
    record_audit(container.database, actor_user_id=principal.user_id, tenant_id=principal.tenant_id, action="logout", outcome="success", correlation_id=getattr(request.state, "request_id", None))
    return {"status": "logged_out"}


@router.post("/api-keys")
def create_api_key(payload: ApiKeyRequest, request: Request, principal: Principal = Depends(current_principal), container: ApplicationContainer = Depends(get_container)):
    if not principal.can("manage_api_keys"):
        raise HTTPException(status_code=403, detail="Permission denied.")
    raw, now = "llmops_" + token_urlsafe(32), datetime.now(timezone.utc)
    row = ApiKeyRow(key_id=str(uuid4()), key_hash=hash_api_key(raw), prefix=raw[:16], user_id=principal.user_id, tenant_id=principal.tenant_id, name=payload.name.strip(), created_at=now, expires_at=now + timedelta(days=payload.expires_days))
    with _db(container).session() as session:
        session.add(row)
    record_audit(container.database, actor_user_id=principal.user_id, tenant_id=principal.tenant_id, action="api_key.create", outcome="success", resource_type="api_key", resource_id=row.key_id, correlation_id=getattr(request.state, "request_id", None))
    return {"key_id": row.key_id, "name": row.name, "prefix": row.prefix, "api_key": raw, "expires_at": row.expires_at}
