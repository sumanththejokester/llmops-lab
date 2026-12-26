from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies import ApplicationContainer
from app.api.main import create_app
from app.core.config import Settings, settings
from app.persistence.database import Database
from app.persistence.models import Base, MembershipRow, TenantRow, UserRow
from app.security.auth import hash_password, verify_password


def test_password_hash_is_salted_and_verifies():
    first = hash_password("correct horse battery staple")
    second = hash_password("correct horse battery staple")
    assert first != second
    assert verify_password("correct horse battery staple", first)
    assert not verify_password("wrong password", first)


def test_protected_mode_bootstrap_login_logout_and_api_key(tmp_path):
    database = Database(Settings(database_url=f"sqlite:///{tmp_path / 'security.db'}"))
    Base.metadata.create_all(database.engine)
    original_mode = settings.auth_mode
    original_secret = settings.auth_jwt_secret
    original_persistence = settings.persistence_backend
    original_jobs = settings.job_backend
    object.__setattr__(settings, "auth_mode", "jwt")
    object.__setattr__(settings, "auth_jwt_secret", "x" * 48)
    object.__setattr__(settings, "persistence_backend", "file")
    object.__setattr__(settings, "job_backend", "local")
    container = ApplicationContainer(database=database)
    try:
        app = create_app(container)
        with TestClient(app) as client:
            assert client.get("/api/v1/models").status_code == 401
            boot = client.post("/api/v1/auth/bootstrap", json={"email": "admin@example.com", "password": "correct horse battery staple", "tenant_name": "Tenant A"})
            assert boot.status_code == 201, boot.text
            token = boot.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            assert client.get("/api/v1/models", headers=headers).status_code == 200
            key = client.post("/api/v1/auth/api-keys", headers=headers, json={"name": "automation"})
            assert key.status_code == 200, key.text
            api_key = key.json()["api_key"]
            assert client.get("/api/v1/models", headers={"Authorization": f"ApiKey {api_key}"}).status_code == 200
            assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
            assert client.get("/api/v1/models", headers=headers).status_code == 401
            login = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "correct horse battery staple"})
            assert login.status_code == 200
    finally:
        object.__setattr__(settings, "auth_mode", original_mode)
        object.__setattr__(settings, "auth_jwt_secret", original_secret)
        object.__setattr__(settings, "persistence_backend", original_persistence)
        object.__setattr__(settings, "job_backend", original_jobs)
        database.close()


def test_security_headers_are_present():
    original_mode = settings.auth_mode
    original_persistence = settings.persistence_backend
    original_jobs = settings.job_backend
    object.__setattr__(settings, "auth_mode", "disabled")
    object.__setattr__(settings, "persistence_backend", "file")
    object.__setattr__(settings, "job_backend", "local")
    try:
        with TestClient(create_app(ApplicationContainer())) as client:
            response = client.get("/health/live")
            assert response.status_code == 200
            assert response.headers["X-Content-Type-Options"] == "nosniff"
            assert response.headers["X-Frame-Options"] == "DENY"
            assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]
    finally:
        object.__setattr__(settings, "auth_mode", original_mode)
        object.__setattr__(settings, "persistence_backend", original_persistence)
        object.__setattr__(settings, "job_backend", original_jobs)


def test_protected_chat_is_tenant_scoped(tmp_path):
    database = Database(Settings(database_url=f"sqlite:///{tmp_path / 'tenants.db'}"))
    Base.metadata.create_all(database.engine)
    original_mode = settings.auth_mode
    original_secret = settings.auth_jwt_secret
    original_persistence = settings.persistence_backend
    original_jobs = settings.job_backend
    object.__setattr__(settings, "auth_mode", "jwt")
    object.__setattr__(settings, "auth_jwt_secret", "y" * 48)
    object.__setattr__(settings, "persistence_backend", "file")
    object.__setattr__(settings, "job_backend", "local")
    container = ApplicationContainer(database=database)
    try:
        app = create_app(container)
        with TestClient(app) as client:
            boot = client.post("/api/v1/auth/bootstrap", json={"email": "a@example.com", "password": "correct horse battery staple", "tenant_name": "Tenant A"})
            token_a = boot.json()["access_token"]
            created = client.post("/api/v1/chat/conversations", headers={"Authorization": f"Bearer {token_a}"}, json={"title": "private"})
            assert created.status_code == 201
            conversation_id = created.json()["conversation_id"]
            tenant_b, user_b = str(uuid4()), str(uuid4())
            with database.session() as session:
                now = datetime.now(timezone.utc)
                session.add(TenantRow(tenant_id=tenant_b, name="Tenant B", slug="tenant-b", created_at=now))
                session.add(UserRow(user_id=user_b, email="b@example.com", password_hash=hash_password("correct horse battery staple"), created_at=now))
                session.add(MembershipRow(user_id=user_b, tenant_id=tenant_b, role="user", created_at=now))
            login = client.post("/api/v1/auth/login", json={"email": "b@example.com", "password": "correct horse battery staple"})
            token_b = login.json()["access_token"]
            assert client.get(f"/api/v1/chat/conversations/{conversation_id}", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404

            rag = client.post(
                "/api/v1/rag/conversations",
                headers={"Authorization": f"Bearer {token_a}"},
                json={"title": "private rag", "provider": "ollama", "model": "qwen3:4b"},
            )
            assert rag.status_code == 201, rag.text
            rag_id = rag.json()["conversation_id"]
            assert client.get(
                f"/api/v1/rag/conversations/{rag_id}",
                headers={"Authorization": f"Bearer {token_b}"},
            ).status_code == 404

            job = app.state.jobs.submit(
                "synthetic", lambda: None, tenant_id=boot.json()["tenant_id"]
            )
            assert client.get(
                f"/api/v1/jobs/{job.job_id}",
                headers={"Authorization": f"Bearer {token_b}"},
            ).status_code == 404
            assert client.get(
                f"/api/v1/jobs/{job.job_id}",
                headers={"Authorization": f"Bearer {token_a}"},
            ).status_code == 200
    finally:
        object.__setattr__(settings, "auth_mode", original_mode)
        object.__setattr__(settings, "auth_jwt_secret", original_secret)
        object.__setattr__(settings, "persistence_backend", original_persistence)
        object.__setattr__(settings, "job_backend", original_jobs)
        database.close()
