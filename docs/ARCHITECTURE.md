# Architecture

> About 1–2 screens. Fill the snapshot from VibeHub context (`vibehub_get_context` /
> `GET /api/v1/agent/context`) — never guess values. Re-check after platform setting
> changes and note the date you verified.

## Purpose

One web service renders server-side pages for TraceBoard and stores everything in PostgreSQL.

## Stack snapshot (code is the source of truth)

- Python 3.13, FastAPI, Uvicorn, Jinja2, self-hosted htmx 2.0.4, SQLAlchemy 2, psycopg 3, Alembic,
  argon2-cffi (password hashing)
- Entry: `app.main:app`; container runs `alembic upgrade head` first
- Listen port: 8080 (`PORT`) · probes `GET /healthz`, `GET /readyz`

## VibeHub snapshot (not verified yet — no agent access so far)

| Field | Value |
|-------|--------|
| Service slug | unknown |
| Source / Dockerfile | repo root `Dockerfile` |
| Branch | `main` |
| Port / probes | app expects 8080, `/healthz`, `/readyz` |
| Public web / sign-in | unknown; the app has no login yet |
| Linked components | needs postgres → `DATABASE_URL` |
| Mail / AI gateway | not used |

## Env keys (names only — never values)

| Key / prefix | Purpose |
|--------------|---------|
| `DATABASE_URL` | PostgreSQL |
| `SESSION_SECRET` | Signs the login session cookie; required, app fails at startup without it |
| `DEMO_PASSWORD` | Shared password for the 3 seeded demo accounts; unset skips seeding them |
| `PORT` | Listen port |
| `TEST_DATABASE_URL` | Tests only; tables are dropped |

## Trust boundaries

Browser → app requires a logged-in session for every page except `/`, `/login`, static files,
`/healthz` and `/readyz`. State-changing requests from other sites are rejected; a strict
Content-Security-Policy allows only self-hosted assets.

## Deploy model

- Build and deploy are VibeHub platform operations, separate from local or AI Workspace
  file edits. Builds clone the configured branch from the git remote — commit and push
  first, with the vibe-coder's OK.
