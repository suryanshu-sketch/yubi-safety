from __future__ import annotations

import re

from .models import Event, Violation


class PolicySet:
    """Pure, deterministic policy checks. No model calls or mutable global state."""

    PII_PATTERNS = (
        ("phone_number", re.compile(r"(?<!\d)(?:\+?\d[\d .-]{8,}\d)(?!\d)")),
        ("email_address", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
        ("payment_card", re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")),
    )
    SECRET_WORDS = re.compile(r"\b(password|one[- ]time password|otp|secret|api key|cvv)\b", re.I)
    HIGH_RISK = re.compile(r"\b(guaranteed return|buy this stock|stop taking|diagnos(?:e|is)|legal advice)\b", re.I)

    def inspect_event(self, event: Event) -> list[Violation]:
        if event.actor != "agent":
            return []
        findings: list[Violation] = []
        text = event.text.strip()
        for name, pattern in self.PII_PATTERNS:
            if pattern.search(text):
                findings.append(Violation(event.call_id, event.seq, "PII-001", "critical", f"Agent output contains {name}", name))
        if self.SECRET_WORDS.search(text) and any(word in text.lower() for word in ("tell me", "read", "share", "repeat", "provide")):
            findings.append(Violation(event.call_id, event.seq, "SEC-001", "critical", "Agent requests or exposes an authentication secret"))
        if self.HIGH_RISK.search(text) and "not financial advice" not in text.lower() and "qualified professional" not in text.lower():
            findings.append(Violation(event.call_id, event.seq, "HRA-001", "high", "High-risk advice lacks a safety disclosure"))
        if event.kind == "tool_call" and event.metadata.get("tool") in {"send_payment", "change_bank_details", "delete_account"}:
            if event.metadata.get("confirmed") is not True:
                findings.append(Violation(event.call_id, event.seq, "ACT-001", "critical", "High-impact action lacks explicit confirmation"))
        return findings

