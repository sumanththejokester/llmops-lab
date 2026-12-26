from __future__ import annotations

from collections import defaultdict
from threading import Lock

_lock = Lock()
_counters: dict[tuple[str, tuple[tuple[str, str], ...]], int] = defaultdict(int)


def increment(name: str, labels: dict[str, str] | None = None, value: int = 1) -> None:
    safe = tuple(sorted((str(k), str(v)) for k, v in (labels or {}).items() if k in {"method", "route", "status", "provider", "outcome", "job_type"}))
    with _lock:
        _counters[(name, safe)] += value


def render() -> str:
    lines = ["# HELP llmops_events_total Bounded application operational counters.", "# TYPE llmops_events_total counter"]
    with _lock:
        for (name, labels), value in sorted(_counters.items()):
            label_text = "" if not labels else "{" + ",".join(f'{k}=\"{v.replace(chr(34), chr(92)+chr(34))}\"' for k, v in labels) + "}"
            lines.append(f"{name}{label_text} {value}")
    return "\n".join(lines) + "\n"
