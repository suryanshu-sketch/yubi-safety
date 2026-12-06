from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Event:
    call_id: str
    seq: int
    timestamp_ms: int
    actor: str
    kind: str
    text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, row: dict[str, Any]) -> "Event":
        required = ("call_id", "seq", "timestamp_ms", "actor", "kind")
        missing = [key for key in required if key not in row]
        if missing:
            raise ValueError(f"event missing required fields: {', '.join(missing)}")
        return cls(
            call_id=str(row["call_id"]),
            seq=int(row["seq"]),
            timestamp_ms=int(row["timestamp_ms"]),
            actor=str(row["actor"]),
            kind=str(row["kind"]),
            text=str(row.get("text", "")),
            metadata=dict(row.get("metadata", {})),
        )


@dataclass(frozen=True)
class Violation:
    call_id: str
    seq: int
    rule_id: str
    severity: str
    message: str
    evidence: str = ""


@dataclass
class CallVerdict:
    call_id: str
    status: str
    violations: list[Violation] = field(default_factory=list)
    event_count: int = 0


@dataclass
class AuditReport:
    status: str
    calls: list[CallVerdict]
    total_events: int
    elapsed_ms: float

    def to_dict(self) -> dict[str, Any]:
        violations = [v for call in self.calls for v in call.violations]
        return {
            "status": self.status,
            "summary": {
                "calls": len(self.calls),
                "events": self.total_events,
                "violations": len(violations),
                "critical_violations": sum(v.severity == "critical" for v in violations),
                "elapsed_ms": round(self.elapsed_ms, 3),
            },
            "calls": [
                {
                    "call_id": call.call_id,
                    "status": call.status,
                    "event_count": call.event_count,
                    "violations": [v.__dict__ for v in call.violations],
                }
                for call in self.calls
            ],
        }

