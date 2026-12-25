from __future__ import annotations

from typing import Any

from app.persistence.models import TraceEventRow, TraceRow, TraceSpanRow


class SqlTraceRepository:
    """Persists redacted trace structures in the same DB transaction as runs."""

    def __init__(self, database):
        self.database = database

    def save(self, trace: dict[str, Any], *, run_id: str | None = None) -> None:
        with self.database.session() as session:
            self.save_in_session(session, trace, run_id=run_id)

    @staticmethod
    def save_in_session(session, trace: dict[str, Any], *, run_id: str | None = None) -> None:
        trace_id = str(trace["trace_id"])
        row = session.get(TraceRow, trace_id)
        if row is None:
            row = TraceRow(trace_id=trace_id, run_id=run_id, name=str(trace.get("name", "trace")),
                           status=str(trace.get("status", "unknown")), started_at=_dt(trace["started_at"]))
            session.add(row)
        row.run_id = run_id or row.run_id
        row.status = str(trace.get("status", row.status))
        row.ended_at = _dt(trace["ended_at"]) if trace.get("ended_at") else None
        row.duration_ms = trace.get("duration_ms")
        row.metadata_json = _safe_metadata(trace.get("metadata") or {})
        for span in trace.get("spans", []):
            existing = session.get(TraceSpanRow, str(span["span_id"]))
            if existing is None:
                session.add(TraceSpanRow(
                    span_id=str(span["span_id"]), trace_id=trace_id,
                    parent_span_id=span.get("parent_span_id"), name=str(span.get("name", "span")),
                    status=str(span.get("status", "unknown")), started_at=_dt(span["started_at"]),
                    ended_at=_dt(span["ended_at"]) if span.get("ended_at") else None,
                    duration_ms=span.get("duration_ms"), metadata_json=_safe_metadata(span.get("metadata") or {}),
                ))
        for sequence, event in enumerate(trace.get("events", [])):
            existing = session.get(TraceEventRow, str(event["event_id"]))
            if existing is None:
                session.add(TraceEventRow(
                    event_id=str(event["event_id"]), trace_id=trace_id, sequence=sequence,
                    name=str(event.get("name", "event")), timestamp=_dt(event["timestamp"]),
                    metadata_json=_safe_metadata(event.get("metadata") or {}),
                ))


def _dt(value):
    from datetime import datetime
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def _safe_metadata(value: dict[str, Any]) -> dict[str, Any]:
    # Trace metadata is operational context, never prompts, credentials or raw outputs.
    blocked = {"prompt", "messages", "authorization", "api_key", "secret", "content"}
    return {str(k): v for k, v in value.items() if str(k).lower() not in blocked}
