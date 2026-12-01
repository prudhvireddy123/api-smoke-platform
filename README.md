# API Smoke Framework

A YAML-driven API smoke testing framework. Tests are version-controlled in Git, execute concurrently, and persist run/test results in PostgreSQL.

## Requirements

- Python 3.11+
- Docker (for local PostgreSQL) or an existing PostgreSQL 14+ database

## Quick start

```bash
# 1. Create an environment and install
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# 2. Start PostgreSQL
docker compose up -d

# 3. Configure database connection
cp .env.example .env

# 4. Run the sample suite against the demo environment
smoketest run --config examples/sample-suite.yaml --environment demo \
  --environments examples/environments.yaml

# 5. Inspect recent runs
smoketest history --limit 10
smoketest show <run-id>
```

The CLI creates the initial database tables automatically in this starter implementation. For controlled production schema changes, use the included Alembic migrations:

```bash
pip install alembic
alembic upgrade head
```

## YAML format

```yaml
suite:
  name: catalog-smoke
  description: Basic catalog API checks
  timeout_seconds: 20
  max_concurrency: 10

tests:
  - name: list-items
    method: GET
    endpoint: /v1/items
    headers:
      Accept: application/json
    assertions:
      - type: status_code
        expected: 200
      - type: response_time
        operator: less_than
        expected: 1500
      - type: json_path
        path: "$.items"
        operator: exists

  - name: create-item
    method: POST
    endpoint: /v1/items
    payload:
      name: smoke-test-item
    assertions:
      - type: status_code
        expected: 201
      - type: json_path
        path: "$.id"
        operator: exists
```

Supported methods: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`.

Assertion types:
- `status_code`: exact HTTP status.
- `response_time`: `less_than`, `less_than_or_equal`, `greater_than`, `greater_than_or_equal`.
- `json_path`: `exists`, `not_exists`, `equals`, `not_equals`, `contains`, `greater_than`, `less_than`.
- `header`: check a response header using `equals`, `contains`, or `exists`.

JSONPath assertions use `jsonpath-ng`. For `equals` and similar comparisons, the assertion passes if any selected JSONPath value matches the expected value.

## Environments

```yaml
environments:
  dev:
    base_url: https://api-dev.example.com
  stage:
    base_url: https://api-stage.example.com
  prod:
    base_url: https://api.example.com
```

The suite contains relative endpoints only. Environment-specific hosts are selected at runtime.

## CLI

```bash
smoketest run --config examples/sample-suite.yaml --environment stage \
  --environments examples/environments.yaml

smoketest run --config examples/sample-suite.yaml --environment stage \
  --environments examples/environments.yaml --dry-run

smoketest history --limit 20
smoketest show 1
```

`--dry-run` validates and prints the planned requests without sending them or writing a run to the database.

## Security and operational notes

- Put credentials in environment variables or a secrets manager; do not commit secrets in YAML.
- Do not put production write/delete operations in a smoke suite unless they use dedicated test resources and cleanup.
- Response bodies are persisted for diagnostics. Avoid returning secrets or personal data from smoke endpoints; consider adding redaction before production use.
- TLS verification is enabled by default. Do not disable it in production.
- Each request has a timeout. A failed request or assertion marks its test as failed; other independent tests continue.
- Parallel execution is bounded by `max_concurrency`.
- Retries are intentionally omitted initially: retries can hide transient failures and distort latency. Add explicit retry policies only after defining the desired SLI semantics.
- The initial schema uses JSON columns and stores a snapshot of each result. Consider retention/partitioning once execution volume grows.

## Project layout

```text
smokecheck/
  cli.py
  config.py
  db.py
  models.py
  runner.py
  assertions.py
examples/
tests/
alembic/
```
