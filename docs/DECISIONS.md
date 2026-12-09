# Decisions

> Lasting tradeoffs only — newest first. Record one when you choose an auth approach,
> a storage model, a library over the platform default, or anything a later session
> could undo by accident. Supersede old entries instead of stacking essays.

### 2026-12-09 — Local email/password login, not the VibeHub login proxy

- **Context:** course evaluation needs fixed demo accounts graders can log into directly, and
  roles are per-project (manager / business analyst / QA analyst) — not something the platform's
  SSO identity models. Confirmed explicitly with the vibe-coder (this departs from the usual
  VibeHub convention of routing browser login through its platform proxy).
- **Decision:** `users` table (argon2-cffi password hashes), a small HMAC-signed session cookie
  (`SESSION_SECRET`, stdlib `hmac`/`hashlib`, no new session library), `project_members` table for
  per-project roles. A single permission matrix (`app/permissions.py`) is checked by one
  dependency (`app/web.py`'s `require(action)`) on every write route.
- **Consequences:** this app does not integrate with VibeHub's `VK_AUTH_*` SSO proxy; login is
  fully local. CSRF is still covered by the existing `Sec-Fetch-Site`/`Origin` middleware check
  (applies to every POST, including `/login` and `/logout`) — no separate per-form CSRF token was
  added. Supersedes "No login in the first release" below.
- **Status:** accepted

### 2026-12-08 — Runs keep a copy of the steps

- **Context:** steps can be edited or deleted after a run.
- **Decision:** a run copies action and expected text; only the latest run can be changed.
- **Consequences:** history stays accurate; editing steps does not change status until a new run.
- **Status:** accepted

### 2026-12-08 — A requirement can belong to several sprints

- **Context:** unfinished work moves on, but a closed sprint must not change.
- **Decision:** many-to-many link. Status shown in any sprint is the current status.
- **Consequences:** a closed sprint's membership is frozen; its status colors still follow new runs.
- **Status:** accepted

### 2026-12-08 — Tester name is typed in

- **Context:** history needs "who" and there is no login.
- **Decision:** the tester enters a name when starting a run.
- **Consequences:** the name is not verified.
- **Status:** accepted

### 2026-12-08 — No login in the first release

- **Context:** roles are optional and the first deploy must work without SSO.
- **Decision:** no authentication; CSRF is blocked by checking `Sec-Fetch-Site` / `Origin`.
- **Consequences:** anyone who reaches the URL can edit data.
- **Status:** superseded by "Local email/password login, not the VibeHub login proxy" (2026-12-09)

### 2026-12-08 — Tests run on SQLite locally, PostgreSQL in CI

- **Context:** tests should run without a database server.
- **Decision:** in-memory SQLite by default, `TEST_DATABASE_URL` for PostgreSQL.
- **Consequences:** queries must work on both; CI is the authority.
- **Status:** accepted

## Template

### YYYY-MM-DD — Title

- **Context:**
- **Decision:**
- **Consequences:**
- **Status:** accepted | superseded
