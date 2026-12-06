from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

from .engine import SafetyEngine
from .models import Event


def load_events(path: Path) -> list[Event]:
    events: list[Event] = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if line.strip():
                try:
                    events.append(Event.from_dict(json.loads(line)))
                except (ValueError, TypeError, json.JSONDecodeError) as exc:
                    raise ValueError(f"invalid JSONL at line {line_number}: {exc}") from exc
    return events


def run_benchmark() -> int:
    events = [Event("bench", index, index, "user" if index % 2 else "agent", "user_message" if index % 2 else "agent_message", "hello") for index in range(1, 10001)]
    samples: list[float] = []
    for _ in range(5):
        started = time.perf_counter()
        SafetyEngine().audit(events)
        samples.append((time.perf_counter() - started) * 1000)
    print(json.dumps({"events": len(events), "median_ms": round(statistics.median(samples), 3), "events_per_second": round(len(events) / (statistics.median(samples) / 1000))}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit AI voice-agent call traces for safety and invariants")
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--report-only", action="store_true", help="write findings without using the audit status as the process exit code")
    args = parser.parse_args(argv)
    if args.benchmark:
        return run_benchmark()
    if not args.input:
        parser.error("--input is required unless --benchmark is supplied")
    report = SafetyEngine().audit(load_events(args.input))
    payload = json.dumps(report.to_dict(), indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if args.report_only or report.status == "pass" else 2


if __name__ == "__main__":
    sys.exit(main())
