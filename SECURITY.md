# Security model and operating policy

Protected API mode uses PostgreSQL-backed users, tenants, memberships, scrypt password hashes, short-lived HS256 access tokens, revocation records and hashed API keys. Roles are administrator, operator, user and viewer; permissions are enforced in API dependencies and high-risk agent tools fail closed.

Resource ownership is tenant metadata for newly created chat records and must be present for protected access. Legacy unowned records are rejected rather than assigned implicitly. A controlled bootstrap/migration decision is required before exposing historical private data in protected mode.

Python and browser tools remain disabled unless a credible isolated backend is configured. The in-process Python helper is not a sandbox. Browser/search integration must use `validate_remote_url`, block private/metadata destinations, bound requests and treat content as untrusted.

Audit rows are append-oriented operational records, not tamper-proof security logs. They exclude passwords, tokens, prompts and raw tool output. OpenTelemetry is optional and metrics use bounded labels only.

See [PHASE5_6_ACCEPTANCE.md](PHASE5_6_ACCEPTANCE.md) for the current authorization matrix. Protected Chat/RAG objects, local jobs and operation-result reads reject guessed or unowned IDs; legacy records are not assigned automatically. Dataset, vector, artifact, MLflow and full worker propagation still require isolated PostgreSQL/Qdrant/Redis verification.
