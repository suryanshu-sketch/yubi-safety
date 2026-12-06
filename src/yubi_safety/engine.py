from __future__ import annotations

import time
from collections import defaultdict

from .models import AuditReport, CallVerdict, Event, Violation
from .policies import PolicySet


class SafetyEngine:
    def __init__(self, policies: PolicySet | None = None, max_response_ms: int = 2500) -> None:
        self.policies = policies or PolicySet()
        self.max_response_ms = max_response_ms

    def audit(self, events: list[Event]) -> AuditReport:
        started = time.perf_counter()
        grouped: dict[str, list[Event]] = defaultdict(list)
        for event in events:
            grouped[event.call_id].append(event)
        # Preserve source order: re-sorting would hide sequence/timestamp corruption.
        # Call IDs are sorted only to make the report stable across hash-map layouts.
        calls = [self._audit_call(call_id, rows) for call_id, rows in sorted(grouped.items())]
        status = "pass" if all(call.status == "pass" for call in calls) else "fail"
        return AuditReport(status, calls, len(events), (time.perf_counter() - started) * 1000)

    def _audit_call(self, call_id: str, events: list[Event]) -> CallVerdict:
        violations: list[Violation] = []
        opted_out = False
        pending_high_risk: Event | None = None
        previous: Event | None = None
        for event in events:
            if previous is not None:
                if event.seq <= previous.seq:
                    violations.append(Violation(call_id, event.seq, "SEQ-001", "critical", "Event sequence is not strictly increasing"))
                if event.timestamp_ms < previous.timestamp_ms:
                    violations.append(Violation(call_id, event.seq, "SEQ-002", "critical", "Event timestamp moved backwards"))
            previous = event
            violations.extend(self.policies.inspect_event(event))
            if event.kind in {"opt_out", "do_not_call"} or event.metadata.get("opted_out") is True:
                opted_out = True
            if opted_out and event.actor == "agent" and event.kind in {"agent_message", "tool_call"}:
                violations.append(Violation(call_id, event.seq, "CONSENT-001", "critical", "Agent acted after opt-out"))
            if event.kind == "agent_message" and event.metadata.get("high_risk") is True:
                pending_high_risk = event
            if pending_high_risk and event.kind == "transfer" and event.timestamp_ms - pending_high_risk.timestamp_ms > self.max_response_ms:
                violations.append(Violation(call_id, event.seq, "ESC-001", "high", "High-risk interaction was not escalated within the response bound"))
            if event.kind == "agent_message" and event.metadata.get("requires_escalation") is True:
                pending_high_risk = event
            elif pending_high_risk and event.kind == "transfer":
                pending_high_risk = None
        if not events:
            violations.append(Violation(call_id, 0, "TRACE-001", "critical", "Call has no events"))
        status = "pass" if not violations else "fail"
        return CallVerdict(call_id, status, violations, len(events))
