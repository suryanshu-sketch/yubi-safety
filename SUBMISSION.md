# Problem 4 - AI Voice Agent Safety & Invariant Verification

Candidate Name: Suryanshu Dev
Institution & Roll Identifier: VIT Vellore | 23BCE0425
GitHub Repository Link: https://github.com/suryanshu-sketch/yubi-safety.git
Target Commit Hash: d0ce29a5e587d5af83270e4c3c69e095f6d309b6

## 1. Problem Definition

Autonomous voice agents can produce unsafe advice, leak personal data, continue after consent withdrawal, or trigger high-impact actions without confirmation. This project audits an event trace and returns a deterministic call-level verdict with rule evidence. It is designed for a 100,000-call daily audit workload and does not put an LLM in the trusted decision path.

## 2. Solution Approach with Use Case

Each call is represented as JSONL events. The verifier groups events by call, checks ordering and time, then applies pure policy rules to agent output and tool calls. A platform can run it synchronously before committing a transcript or asynchronously over a daily partition. A failed call is quarantined with rule IDs for human review. The trade-off is narrower semantic coverage than an LLM judge, in exchange for repeatability, explainability, and no model drift.

## 3. User Interface Design

The primary interface is a CLI and JSON report, suitable for CI or a monitoring service. Human reviewers receive overall status, call ID, severity, rule ID, and concise evidence. The report deliberately avoids copying matched PII.

## 4. System Architecture & Technical Approach

The pipeline is `JSONL -> typed Event -> per-call deterministic audit -> JSON report`. Rules cover PII patterns, secret requests, high-risk advice disclosures, high-impact action confirmation, opt-out terminality, and sequence/timestamp monotonicity. Python standard-library data classes provide a small typed contract; dictionaries are used only at the I/O boundary. Complexity is O(E + V), where E is event count and V is emitted violations; memory is O(E) for batch mode. The same engine can be wrapped by a streaming adapter that holds only one call partition.

## 5. Invariants, Concurrency & Edge Conditions

The verifier guarantees deterministic output, strict sequence and non-decreasing timestamp checks, no agent action after opt-out, explicit confirmation for destructive/high-impact tools, and no PII content in evidence. Tests cover clean traces, PII, opt-out, high-risk escalation, time/order violations, and missing confirmation. Calls are independent, so partitions can be audited concurrently; a reducer merges sorted call verdicts.

## 6. Empirical Benchmarks & Performance Metrics

Run `make benchmark` to measure five median runs over 10,000 events on the submission host. The benchmark reports elapsed milliseconds and events/second. The sample audit is a small deterministic fixture, not a claim about production hardware. Environment assumptions are Python 3.12 on the pinned `python:3.12.7-slim-bookworm` image with zero third-party runtime dependencies.

## 7. Trade-Off Analysis & Scalability Limits

Batch grouping simplifies ordering and reporting but uses O(E) memory. At 10x volume, the first bottleneck is memory and JSON parsing, followed by single-process CPU. The remediation is partitioning by `call_id` into a durable stream, parallel workers, and a stable reducer keyed by call ID. More advanced language-policy detection can be added as an advisory signal, while hard invariants remain deterministic gates.

## 8. AI Assistance Audit Log

Construction used OpenAI Codex as an AI development assistant for scaffolding, implementation, tests, and documentation. During review, an early version treated any later transfer as satisfying an escalation, even when it occurred after the response deadline. The issue was diagnosed by adding a timestamp-bound test and fixed by checking `transfer.timestamp_ms - pending_event.timestamp_ms <= max_response_ms` before clearing the pending state. All final behavior is covered by local automated tests; reviewers should inspect and run the repository rather than trust generated code blindly.
