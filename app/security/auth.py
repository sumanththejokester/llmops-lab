from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import scrypt, sha256
import hmac
import jwt
from fastapi import Depends, Header, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from secrets import token_urlsafe
from uuid import uuid4
from sqlalchemy import select

from app.core.config import settings
from app.persistence.models import ApiKeyRow, MembershipRow, RevokedTokenRow, TenantRow, UserRow

ROLES = {"administrator", "operator", "user", "viewer"}
ROLE_PERMISSIONS = {
    "administrator": {"read", "write", "execute", "cancel", "admin", "manage_users", "manage_api_keys", "manage_routing"},
    "operator": {"read", "write", "execute", "cancel", "manage_api_keys"},
    "user": {"read", "write", "execute", "cancel"},
    "viewer": {"read"},
}
bearer = HTTPBearer(auto_error=False)


def _expired(value: datetime | None) -> bool:
    if value is None:
        return False
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value <= datetime.now(timezone.utc)


@dataclass(frozen=True)
class Principal:
    user_id: str
    email: str
    tenant_id: str
    role: str
    permissions: frozenset[str]
    auth_type: str
    token_id: str | None = None

    def can(self, permission: str) -> bool:
        return permission in self.permissions


def hash_password(password: str) -> str:
    if not isinstance(password, str) or len(password) < 12 or len(password) > 256:
        raise ValueError("Password must be between 12 and 256 characters.")
    salt = token_urlsafe(16).encode()
    digest = scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, n, r, p, salt_hex, digest_hex = encoded.split("$", 5)
        if scheme != "scrypt":
            return False
        candidate = scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(candidate.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def hash_api_key(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def _secret() -> str:
    if settings.auth_mode.strip().lower() != "jwt":
        return settings.auth_jwt_secret or "development-disabled-auth"
    if not settings.auth_jwt_secret or len(settings.auth_jwt_secret) < 32:
        raise RuntimeError("LLMOPS_AUTH_JWT_SECRET must be at least 32 characters in protected mode.")
    return settings.auth_jwt_secret


def issue_access_token(principal: Principal) -> str:
    now = datetime.now(timezone.utc)
    claims = {"sub": principal.user_id, "tid": principal.tenant_id, "jti": str(uuid4()), "iat": now, "exp": now + timedelta(seconds=settings.auth_access_ttl_seconds), "iss": settings.auth_jwt_issuer, "aud": settings.auth_jwt_audience}
    return jwt.encode(claims, _secret(), algorithm="HS256")


def _principal_from_row(session, user: UserRow, tenant_id: str, auth_type: str, token_id: str | None = None) -> Principal | None:
    membership = session.scalar(select(MembershipRow).where(MembershipRow.user_id == user.user_id, MembershipRow.tenant_id == tenant_id))
    tenant = session.get(TenantRow, tenant_id)
    if not user.active or membership is None or tenant is None or not tenant.active or membership.role not in ROLES:
        return None
    return Principal(user.user_id, user.email, tenant_id, membership.role, frozenset(ROLE_PERMISSIONS[membership.role]), auth_type, token_id)


def authenticate_credentials(database, credentials: HTTPAuthorizationCredentials | None) -> Principal:
    if settings.auth_mode.strip().lower() != "jwt":
        return Principal("local-development", "local@development", "local-development", "administrator", frozenset(ROLE_PERMISSIONS["administrator"]), "development")
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    value = credentials.credentials
    with database.session() as session:
        if credentials.scheme.lower() == "bearer":
            try:
                claims = jwt.decode(value, _secret(), algorithms=["HS256"], issuer=settings.auth_jwt_issuer, audience=settings.auth_jwt_audience, options={"require": ["sub", "tid", "jti", "exp", "iss", "aud"]})
            except jwt.PyJWTError as exc:
                raise HTTPException(status_code=401, detail="Invalid or expired access token.") from exc
            if session.get(RevokedTokenRow, claims["jti"]):
                raise HTTPException(status_code=401, detail="Access token has been revoked.")
            user = session.get(UserRow, claims["sub"])
            principal = _principal_from_row(session, user, claims["tid"], "jwt", claims["jti"]) if user else None
        else:
            if not value.startswith("llmops_"):
                raise HTTPException(status_code=401, detail="Unsupported authentication scheme.")
            row = session.scalar(select(ApiKeyRow).where(ApiKeyRow.key_hash == hash_api_key(value), ApiKeyRow.active.is_(True)))
            if row is None or _expired(row.expires_at):
                raise HTTPException(status_code=401, detail="Invalid or expired API key.")
            user = session.get(UserRow, row.user_id)
            principal = _principal_from_row(session, user, row.tenant_id, "api_key", row.key_id) if user else None
            if principal:
                row.last_used_at = datetime.now(timezone.utc)
        if principal is None:
            raise HTTPException(status_code=403, detail="User or tenant is disabled.")
        return principal


def current_principal(request: Request, authorization: str | None = Header(default=None)) -> Principal:
    principal = getattr(request.state, "principal", None)
    if principal is not None:
        return principal
    database = getattr(getattr(request.app.state, "container", None), "database", None)
    if database is None and settings.auth_mode.strip().lower() == "jwt":
        raise HTTPException(status_code=503, detail="Protected authentication requires PostgreSQL.")
    credentials = None
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme and value:
            credentials = HTTPAuthorizationCredentials(scheme=scheme, credentials=value)
    principal = authenticate_credentials(database, credentials)
    request.state.principal = principal
    return principal


def require_permission(permission: str):
    def dependency(principal: Principal = Depends(current_principal)) -> Principal:
        if not principal.can(permission):
            raise HTTPException(status_code=403, detail="Permission denied.")
        return principal
    return dependency


def require_authenticated(principal: Principal = Depends(current_principal)) -> Principal:
    return principal


def assert_tenant_access(principal: Principal, metadata: dict | None) -> None:
    """Fail closed for protected resources; legacy unowned records are not guessed."""
    if settings.auth_mode.strip().lower() != "jwt":
        return
    if (metadata or {}).get("tenant_id") != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Resource not found.")


def tenant_metadata(principal: Principal, metadata: dict | None = None) -> dict:
    value = dict(metadata or {})
    if settings.auth_mode.strip().lower() == "jwt":
        value["tenant_id"] = principal.tenant_id
    return value
