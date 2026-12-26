# Disaster recovery runbook

Back up PostgreSQL with `scripts/backup-postgres.ps1 -OutputDirectory <isolated-dir> -DatabaseUrl <url>` and Qdrant with `scripts/backup-qdrant.ps1 -Collection <collection> -OutputDirectory <isolated-dir>`. Manifests contain timestamps, schema revision or collection identity and checksums where supported. Restore PostgreSQL only to an explicitly supplied isolated target using `scripts/restore-postgres.ps1`.

After restore, validate Alembic revision, relational counts, execution history, artifact checksums and Qdrant collection dimensions/configuration. Reconcile document metadata and vector generations before serving retrieval. Redis caches and active leases are disposable: do not restore ownership leases; restart workers conservatively and re-acquire coordination state.

Targets are operational goals, not guarantees: RPO 24 hours for scheduled backups and RTO 4 hours for isolated local recovery until measured in the target environment. Provider outage uses local routes or explicit failure; interrupted migrations require restore and forward migration; artifact loss requires manifest-driven detection and reconciliation.
