# Security model and operating policy

Protected API mode uses PostgreSQL-backed users, tenants, memberships, scrypt password hashes, short-lived HS256 access tokens, revocation records and hashed API keys. Roles are administrator, operator, user and viewer; permissions are enforced in API dependencies and high-risk agent tools fail closed.

Resource ownership is tenant metadata for newly created chat records and must be present for protected access. Legacy unowned records are rejected rather than assigned implicitly. A controlled bootstrap/migration decision is required before exposing historical private data in protected mode.

Python and browser tools remain disabled unless a credible isolated backend is configured. The in-process Python helper is not a sandbox. Browser/search integration must use `validate_remote_url`, block private/metadata destinations, bound requests and treat content as untrusted.

Audit rows are append-oriented operational records, not tamper-proof security logs. They exclude passwords, tokens, prompts and raw tool output. OpenTelemetry is optional and metrics use bounded labels only.

See [PHASE5_6_ACCEPTANCE.md](PHASE5_6_ACCEPTANCE.md) for the current authorization matrix. Protected Chat/RAG objects, local jobs and operation-result reads reject guessed or unowned IDs; legacy records are not assigned automatically. Dataset, vector, artifact, MLflow and full worker propagation still require isolated PostgreSQL/Qdrant/Redis verification.

## 2026-12-26 verification boundary

The isolated phase56 deployment verified PostgreSQL-backed JWT bootstrap and
authenticated API access, Qdrant payload isolation primitives, Redis restart
coordination recovery, bounded authenticated metrics, and non-root application
containers. The complete repository-wide authorization matrix and Prometheus
credentialed scrape remain open. Python execution and browser/search remain
disabled; no unsafe in-process execution was enabled.

## Dependency scan exceptions and unverified packages

CI runs `pip-audit` and fails on every actionable finding. The only current
exception is `CVE-2026-137940` for transitive `Pillow 13.0.0`: the advisory
affects Pillow through 13.0.0, is CVSS 4.7 / Medium, and can crash a process
when `ImageMath` evaluates division or modulo of a crafted mode-`I` TIFF
pixel (`INT32_MIN / -1`). Pillow 13.1.0 is the upstream patched version, but
it is not published on the configured package index as of 2026-12-26, so no
safe compatible upgrade can currently be resolved. The application has no
`PIL`, `ImageMath`, TIFF, or image-upload processing path; document ingestion
currently handles text/PDF flows and Pillow is transitive through dashboard
tooling. Do not enable image processing until Pillow 13.1.0 or a later
verified patched release is available. Review on 2027-01-26 and remove the
exception immediately after a patched package resolves.

`torch==2.14.0+cpu` is installed from the official PyTorch CPU index and is
not auditable by `pip-audit` because the local-version wheel is not on PyPI.
CI separately verifies the exact CPU build and queries OSV for the PyPI
package/version; an empty OSV result is recorded as unverified, not as proof
of safety. CUDA must remain unavailable in CI and containers.
