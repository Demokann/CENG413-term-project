# TraceBoard (CENG413 term project)

A web tool for tracking requirements, sprints and tests:
project → epic → requirement → test case → step → result.

**Features:** projects (create, edit, archive), epics, functional requirements with acceptance
criteria, test cases with ordered steps, linking and copying, sprints, test runs with step results,
derived status, a live sprint board, run history and a dashboard. UI in Turkish, English with
`?lang=en`.

**Not included (optional):** login and roles, evidence attachments, AI features.

**Demo:** create a project → epic → requirement → test case with steps → sprint, add the
requirement → start a run on the test → fail a step → the card moves to Failed on the board.

## Run locally

Needs Python 3.13 and PostgreSQL. With Docker:

```bash
docker run -d --name tb-pg -e POSTGRES_PASSWORD=localdev -e POSTGRES_DB=traceboard -p 55432:5432 postgres:17-alpine
python -m venv .venv
source .venv/Scripts/activate    # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://postgres:localdev@localhost:55432/traceboard
alembic upgrade head
uvicorn app.main:app --port 8080
```

Open http://localhost:8080. The password above is for a throwaway local database only.

## Environment variables

| Name | Purpose |
|------|---------|
| `DATABASE_URL` | PostgreSQL connection (required) |
| `PORT` | Listen port in the container, default 8080 |
| `TEST_DATABASE_URL` | Optional; run tests against PostgreSQL instead of in-memory SQLite. **Its tables are dropped.** |

## Tests and checks

```bash
ruff check .
pytest
bandit -r app migrations
pip-audit -r requirements.txt
```

CI (`.github/workflows/ci.yml`) runs these plus a gitleaks secret scan and an image build.

## Deployment (VibeHub)

- Link a PostgreSQL component to the service so `DATABASE_URL` is injected.
- Service port 8080. Liveness `GET /healthz`, readiness `GET /readyz`.
- The container runs `alembic upgrade head` before starting the server (guarded by a database lock).
- On `SIGTERM` the server drains for up to 20 seconds.
- Runs as user 65532; nothing is written to the container disk.

| Resource | Request | Limit |
|----------|---------|-------|
| CPU | 50m | 500m |
| Memory | 128Mi | 512Mi |

Idle memory measured locally was about 66 MiB.

**There is no login yet:** anyone who can reach the URL can read and change the data.
