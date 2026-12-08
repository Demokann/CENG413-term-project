# AI usage log

All entries: Claude Code (model Claude Sonnet 5.5), 2026-12-08. The code was written by the AI; the
team set the requirements, tried the app locally and decided the direction. No code was edited by
hand up to this point.

| # | Task given to the AI | What the AI produced | What the team changed or decided |
|---|----------------------|----------------------|----------------------------------|
| 1 | Load the VibeHub guidance and connect the VibeHub MCP server | Project orientation; MCP server registered (sign-in left to the team) | Gave the platform instructions and commands |
| 2 | Slice 1 from the team's product brief | Project, epic, requirement and test case screens, database and migration, health endpoints, Dockerfile, CI, tests, docs | Wrote the brief; asked to run it locally before any commit |
| 3 | Restyle the UI only (frontend-design skill from anthropics/skills) | New stylesheet and class hooks, no logic change; system fonts instead of Google Fonts because of the "no web fonts" rule | Asked for a different design afterwards (row 4) |
| 4 | Make the UI like the team's mockup image | Sidebar with icons and a dashboard | Supplied the mockup; chose "look only" over fake sample data, so notifications, profile and "My Tasks" were left out |
| 5 | Finish the unfinished required features, skip optional ones | Sprints, test runs, derived status, live board, run history, filters (FR-07, 08, 14-24), tests | Excluded login/roles, attachments and AI features |

## Choices the AI made that the brief did not specify

- The tester types a name when starting a run (there is no login).
- Only the latest run can be edited; a run keeps a copy of the step texts.
- A requirement can belong to several sprints.

## Mistakes the AI made

- **Edited vendored files.** It ran `ruff check . --fix` before the project's ruff config (which
  excludes `.vibehub/`) existed, so ruff rewrote VibeHub sample code. An earlier file-writing command
  was too long and never ran, while the next command ran anyway. The AI noticed this in the ruff
  output and restored the samples from a fresh clone.
- **Garbled demo data.** It sent Turkish text with Windows `curl` in the wrong encoding, so the demo
  records showed broken letters. Found in a browser check and re-sent as UTF-8.
- **Misleading progress bar.** The first sprint progress bar looked completely filled at 0% because
  the browser's default `<progress>` style was kept. Found in a browser check and fixed.
