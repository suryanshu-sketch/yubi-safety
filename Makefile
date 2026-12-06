.PHONY: run test benchmark

run:
	mkdir -p artifacts
	PYTHONPATH=src python3 -m yubi_safety.cli --input data/sample_calls.jsonl --output artifacts/audit.json --report-only

test:
	PYTHONPATH=src python3 -m unittest discover -s tests -v

benchmark:
	PYTHONPATH=src python3 -m yubi_safety.cli --benchmark
