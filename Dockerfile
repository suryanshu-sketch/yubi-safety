FROM python:3.12.7-slim-bookworm

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
COPY data ./data
COPY tests ./tests
COPY README.md SUBMISSION.md ./

ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

CMD ["python", "-m", "yubi_safety.cli", "--input", "data/sample_calls.jsonl", "--output", "artifacts/audit.json", "--report-only"]
