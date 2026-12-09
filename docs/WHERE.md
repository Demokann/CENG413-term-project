# Where to change what

> Placement map for agents. Prefer **extending an existing module**.
> A new top-level module needs the vibe-coder's OK, a FEATURES row, and an update here.

## Decision tree

1. **Pages / markup** → `app/templates/` · **style** → `app/static/app.css` · **UI text** → `app/i18n.py` (tr and en)
2. **Routes** → `app/routes/` · **probes, middleware order** → `app/main.py`
3. **Tables** → `app/models.py` + a new Alembic revision in `migrations/versions/`
4. **Dependencies** → `requirements.txt` / `requirements-dev.txt`, exact pins
5. **Container image** → `Dockerfile`, `.dockerignore` · **CI** → `.github/workflows/ci.yml`
6. **Tests** → `tests/`
7. **Product / business rule text** → `PRODUCT.md` (then the code that enforces it)

## Path map

| Area | Path | Notes |
|------|------|--------|
| App entry | `app/main.py` | `/healthz`, `/readyz`, security headers, CSRF check, login-required gate |
| Public pages | `app/routes/public.py` | `/` (landing), `/login`, `/logout`; style: `app/static/public.css`, `app/static/login.js` |
| Auth | `app/auth.py` | Password hashing (argon2), signed session cookie |
| Permissions | `app/permissions.py` | The one permission matrix; checked via `require()` in `app/web.py` |
| Demo/seed data | `app/seed.py` | `python -m app.seed`, idempotent, also run by the Dockerfile CMD |
| Dashboard | `app/routes/dashboard.py` | Icons: `app/templates/_icons.html` |
| Projects, epics, members | `app/routes/projects.py` | |
| Requirements | `app/routes/requirements.py` | |
| Test cases, steps | `app/routes/tests.py` | Step partial: `app/templates/_steps.html` |
| Sprints, board | `app/routes/sprints.py` | `open_sprint` guards sprint writes |
| Test runs, history | `app/routes/runs.py` | |
| Status rules | `app/status.py` (pure), `app/derive.py` (rows → status) | Never stored |
| Shared helpers | `app/web.py` | `writable_project` guards archived writes; `require(action)` guards role-based writes |
| Database access | `app/db.py` | Only reader of `DATABASE_URL` |
| Config / secrets | environment only | Key names in `docs/ARCHITECTURE.md` |
| Platform samples | `.vibehub/samples/` | Reference only — not the deployable app |
| Agent maps | `AGENTS.md`, `PRODUCT.md`, `docs/` | Thin indexes — same change-set as code |

## Do not put here

| Temptation | Put it instead in |
|------------|-------------------|
| Uploads, sessions or job state on local disk | a linked component (object storage, Redis, Postgres) |
| Secrets or URLs as constants | environment variables / platform-mounted config |
