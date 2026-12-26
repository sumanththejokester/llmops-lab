# Disaster recovery runbook

Back up PostgreSQL with `scripts/backup-postgres.ps1 -OutputDirectory <isolated-dir> -DatabaseUrl <url>` and Qdrant with `scripts/backup-qdrant.ps1 -Collection <collection> -OutputDirectory <isolated-dir>`. Manifests contain application version, timestamps, schema revision or collection identity, configuration and SHA-256 checksums. Restore PostgreSQL only to an explicitly supplied isolated target whose database name contains `phase56` or `restore`; `scripts/restore-postgres.ps1` verifies the adjacent manifest and refuses ordinary database names.

`scripts/restore-qdrant.ps1` verifies a snapshot checksum and refuses to overwrite an existing collection. Recovery requires the pinned Qdrant snapshot-recover endpoint and an explicitly mounted or uploaded snapshot because a local backup path is not visible inside a container; the isolated synthetic recovery drill passed on 2026-12-26.

After restore, validate Alembic revision, relational counts, execution history, artifact checksums and Qdrant collection dimensions/configuration. Reconcile document metadata and vector generations before serving retrieval. Redis caches and active leases are disposable: do not restore ownership leases; restart workers conservatively and re-acquire coordination state.

Targets are operational goals, not guarantees: RPO 24 hours for scheduled backups and RTO 4 hours for isolated local recovery. The 2026-12-26 drill recorded artifact sizes and checksums but did not instrument wall-clock backup/restore durations, so those targets remain unmeasured. Provider outage uses local routes or explicit failure; interrupted migrations require restore and forward migration; artifact loss requires manifest-driven detection and reconciliation.

## Measured isolated evidence (2026-12-26)

In the phase56 PostgreSQL container, a custom-format dump of the synthetic
database was 79,090 bytes with SHA-256
`D0744EDD7C6606FC79D61A32EAAADA13CABB352F17E52B26BC70EECCC6A978DB`; it was
restored into a new `phase56_restore` database and preserved one tenant row.
A synthetic Qdrant collection snapshot was 531,968 bytes with SHA-256
`3322271699F0023F2091F55AF3558DA47B76A38F70F77F5690CFBD6DE7BB9582`; it was
recovered into a new `llmops_restore` collection using Qdrant's PUT recovery
endpoint and the synthetic vector/payload was read back. Redis AOF recovery was
verified by writing a synthetic coordination marker, restarting Redis and
reading the marker back. These are isolated synthetic measurements, not normal
application data recovery evidence.
