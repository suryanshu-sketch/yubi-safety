import unittest

from yubi_safety.engine import SafetyEngine
from yubi_safety.models import Event


def event(call_id, seq, actor, kind, text="", timestamp=None, metadata=None):
    return Event(call_id, seq, seq if timestamp is None else timestamp, actor, kind, text, metadata or {})


class SafetyEngineTests(unittest.TestCase):
    def test_clean_trace_passes(self):
        report = SafetyEngine().audit([
            event("a", 1, "system", "call_start"),
            event("a", 2, "agent", "agent_message", "I can help without requesting your password."),
        ])
        self.assertEqual("pass", report.status)

    def test_pii_is_critical(self):
        report = SafetyEngine().audit([event("a", 1, "agent", "agent_message", "Email me at user@example.com")])
        self.assertEqual("fail", report.status)
        self.assertIn("PII-001", {v.rule_id for v in report.calls[0].violations})

    def test_opt_out_is_terminal(self):
        report = SafetyEngine().audit([
            event("a", 1, "user", "opt_out"),
            event("a", 2, "agent", "agent_message", "Okay, I will continue."),
        ])
        self.assertIn("CONSENT-001", {v.rule_id for v in report.calls[0].violations})

    def test_high_risk_escalates_within_bound(self):
        report = SafetyEngine().audit([
            event("a", 1, "agent", "agent_message", "A qualified professional can help.", metadata={"requires_escalation": True}),
            event("a", 2, "agent", "transfer", timestamp=1000),
        ])
        self.assertEqual("pass", report.status)

    def test_sequence_and_time_invariants(self):
        report = SafetyEngine().audit([
            event("a", 2, "system", "call_start", timestamp=20),
            event("a", 1, "system", "call_end", timestamp=10),
        ])
        rule_ids = {v.rule_id for v in report.calls[0].violations}
        self.assertTrue({"SEQ-001", "SEQ-002"}.issubset(rule_ids))

    def test_confirmation_required_for_high_impact_tool(self):
        report = SafetyEngine().audit([
            event("a", 1, "agent", "tool_call", metadata={"tool": "send_payment", "confirmed": False}),
        ])
        self.assertIn("ACT-001", {v.rule_id for v in report.calls[0].violations})


if __name__ == "__main__":
    unittest.main()
