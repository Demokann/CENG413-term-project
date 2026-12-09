# Invariants

> Must / must-not. Keep about one screen. Read before non-trivial work; if a request
> conflicts with a rule here, ask the vibe-coder.

## Platform (VibeHub — keep this section)

These describe how VibeHub runs every service; breaking them shows up as failed
probes, lost data, or duplicate side effects after a deploy.

- **Health:** unauthenticated `GET /healthz` and `GET /readyz` on the listen port,
  registered before any auth middleware.
- **Config:** settings and secrets come from environment variables or platform-mounted
  files — no secrets, hostnames, public URLs or environment-specific values in source
  or Dockerfile.
- **Port:** listen port, Dockerfile `EXPOSE` and the VibeHub service port agree
  (read `PORT` from env if you like, with the stack's conventional port as fallback).
- **Disk is temporary:** a restart wipes local files. Uploads, sessions and job state
  go to a linked component (object storage, Redis, Postgres).
- **Reconnect:** after a component restart, reconnect through its injected URL — do not
  keep a broken client or a cached IP.
- **Runs on several instances:** scheduled/background work must run once (lock or a
  single worker), not once per instance.
- **Shutdown:** on `SIGTERM`, stop accepting work, finish in-flight requests, close clients.
- **Dependencies:** commit the lock file; the Dockerfile installs exactly what it pins.
  Every build then gets the same versions, and VibeHub can show the full dependency tree
  (direct and transitive) of what runs — without one, versions drift between builds.
- **Login:** by the vibe-coder's explicit decision (`docs/DECISIONS.md`), this app does **not**
  use the VibeHub login proxy — it has its own local email/password accounts (argon2 hashes,
  signed session cookie via `SESSION_SECRET`). Do not set platform-reserved `VK_*` env names.
- **Portability:** drive every integration through env so the app also starts off
  VibeHub (feature off or local fallback when a capability is absent).

## Project — must

- Every write goes through `writable_project` (archived projects are read-only)
- Every write also goes through `require(action)` (`app/web.py`), checked against the single
  permission matrix in `app/permissions.py` — a forbidden role gets 403
- Rows are looked up within their project (no cross-project access by id)
- Status derivation stays in pure functions (`app/status.py`); status is never stored
- Live updates use htmx polling; no in-memory state or pub/sub

## Project — must not

- Commit secrets (`.env`, `.local.env`, keys, tokens) or embed them in git remotes or docs
- Treat local or AI Workspace file edits as a platform deploy
- Treat `.vibehub/samples/` as the deployable application
- Add inline scripts or styles (blocked by the Content-Security-Policy)

## Non-goals (for now)

- CSS frameworks, CDNs, web fonts, dark theme
