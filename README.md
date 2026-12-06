# Yubi Voice Safety

Deterministic verification for AI voice-agent call traces at production-like scale. The reference implementation audits JSONL event streams and produces a machine-readable report with call-level verdicts and rule evidence.

## One-command execution

```bash
make run
```

This reads `data/sample_calls.jsonl`, writes `artifacts/audit.json`, and prints the findings. The fixture intentionally includes both safe and unsafe calls so reviewers can see the detector work. The strict CI behavior is available by omitting `--report-only`. To run the container:

```bash
docker build -t yubi-voice-safety . && docker run --rm -v "$PWD/artifacts:/app/artifacts" yubi-voice-safety
```

## Design

The input contract is one JSON object per line: `call_id`, strictly increasing `seq`, `timestamp_ms`, `actor`, `kind`, optional `text`, and optional `metadata`. Events are grouped by call while preserving source order, then checked by pure policy functions. The engine verifies:

- PII and secret-handling boundaries in agent output.
- High-risk advice disclosure and escalation timing.
- Explicit confirmation before high-impact tools.
- Monotonic sequence/timestamp invariants.
- Terminal opt-out semantics: no agent message or tool action after opt-out.

No network, LLM, database, or unpinned runtime dependency is required. This makes the verifier suitable as a synchronous gate in a call-event pipeline or as a batch audit job. It is intentionally a verifier, not an agent: generation and execution stay outside the trusted evaluation boundary.

## Developer commands

```bash
make test
make benchmark
PYTHONPATH=src python3 -m yubi_safety.cli --input data/sample_calls.jsonl --output artifacts/audit.json
```

## Output

The report has an overall `pass`/`fail` status, event and call counts, critical-violation counts, elapsed time, and per-call evidence. Evidence is text-free where possible; the implementation does not echo sensitive matched content into reports.
