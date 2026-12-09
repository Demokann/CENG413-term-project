# TraceBoard (CENG413 term project)

A web tool for tracking requirements, sprints and tests:
project → epic → requirement → test case → step → result.

**Features:** a public landing page and login, per-project roles (manager, business analyst, QA
analyst) with server-enforced permissions, projects (create, edit, archive), epics, functional
requirements with acceptance criteria, test cases with ordered steps, linking and copying, sprints,
test runs with step results, derived status, a live sprint board, run history and a dashboard. UI
in Turkish, English with `?lang=en`.

**Not included (optional):** evidence attachments, AI features.

## Demo accounts

Three demo accounts are created at startup if `DEMO_PASSWORD` is set (see below), all sharing that
one password. They are demo-only, for course evaluation -- do not reuse this pattern for real users.

| Email | Role | Can edit |
|-------|------|----------|
| `pm@traceboard.demo` | Manager | Project (edit, archive, members), epics, sprints |
| `ba@traceboard.demo` | Business analyst | Functional requirements and acceptance criteria |
| `qa@traceboard.demo` | QA analyst | Test cases, steps, test runs and step results |

Every member sees every screen; a screen outside their role shows a "Read only" badge and hides
its create/edit/delete controls (the data itself is never hidden).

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
export SESSION_SECRET=$(python -c "import secrets; print(secrets.token_hex(32))")
export DEMO_PASSWORD=localdemo
alembic upgrade head
python -m app.seed
uvicorn app.main:app --port 8080
```

Open http://localhost:8080 and log in with one of the demo accounts above. The database password
and `DEMO_PASSWORD` above are for local/throwaway use only.

## Environment variables

| Name | Purpose |
|------|---------|
| `DATABASE_URL` | PostgreSQL connection (required) |
| `SESSION_SECRET` | Required. Long random value; signs the login session cookie. The app refuses to start without it. |
| `DEMO_PASSWORD` | Optional. Shared password for the three demo accounts (see above); if unset, demo users and demo data are skipped (a warning is logged). |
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
- Set `SESSION_SECRET` (a long random value) and `DEMO_PASSWORD` as service secrets/env vars.
- Service port 8080. Liveness `GET /healthz`, readiness `GET /readyz`.
- The container runs `alembic upgrade head` then the idempotent `python -m app.seed` before
  starting the server (guarded by a database lock).
- On `SIGTERM` the server drains for up to 20 seconds.
- Runs as user 65532; nothing is written to the container disk.

| Resource | Request | Limit |
|----------|---------|-------|
| CPU | 50m | 500m |
| Memory | 128Mi | 512Mi |

Idle memory measured locally was about 66 MiB.

**Login:** local email/password accounts stored in PostgreSQL (argon2 password hashes), not the
platform's own sign-in -- see `docs/DECISIONS.md` for why.
