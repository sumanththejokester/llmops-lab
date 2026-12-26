# Disaster recovery runbook

Back up PostgreSQL with `scripts/backup-postgres.ps1 -OutputDirectory <isolated-dir> -DatabaseUrl <url>` and Qdrant with `scripts/backup-qdrant.ps1 -Collection <collection> -OutputDirectory <isolated-dir>`. Manifests contain application version, timestamps, schema revision or collection identity, configuration and SHA-256 checksums. Restore PostgreSQL only to an explicitly supplied isolated target whose database name contains `phase56` or `restore`; `scripts/restore-postgres.ps1` verifies the adjacent manifest and refuses ordinary database names.

`scripts/restore-qdrant.ps1` verifies a snapshot checksum and refuses to overwrite an existing collection. Recovery still requires the pinned Qdrant snapshot-recover endpoint and an explicitly mounted or uploaded snapshot because a local backup path is not visible inside a container. This is an environmental integration boundary, not a claim of completed Qdrant restoration.

After restore, validate Alembic revision, relational counts, execution history, artifact checksums and Qdrant collection dimensions/configuration. Reconcile document metadata and vector generations before serving retrieval. Redis caches and active leases are disposable: do not restore ownership leases; restart workers conservatively and re-acquire coordination state.

Targets are operational goals, not guarantees: RPO 24 hours for scheduled backups and RTO 4 hours for isolated local recovery until measured in the target environment. Provider outage uses local routes or explicit failure; interrupted migrations require restore and forward migration; artifact loss requires manifest-driven detection and reconciliation.
