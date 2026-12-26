from datetime import datetime, timezone
from uuid import uuid4

from app.persistence.models import AuditEventRow


def record_audit(database, *, actor_user_id=None, tenant_id=None, action, outcome, resource_type=None, resource_id=None, correlation_id=None, metadata=None):
    if database is None:
        return
    with database.session() as session:
        session.add(AuditEventRow(audit_id=str(uuid4()), actor_user_id=actor_user_id, tenant_id=tenant_id, action=action, outcome=outcome, resource_type=resource_type, resource_id=resource_id, correlation_id=correlation_id, metadata_json=metadata or {}, created_at=datetime.now(timezone.utc)))
