# Product

> Team-owned product intent. Written in the vibe-coder's language.
> Agents: record business rules the vibe-coder states in chat here (their words), and
> update the matching `docs/FEATURES.md` row in the same change-set.

## What this is

TraceBoard is a tracker for requirements, sprints and tests (CENG413 term project).
Traceability chain: project → epic → requirement → test case → step → result.

## Who it is for

- **Manager / PM:** creates the project, enters epics, opens sprints and puts requirements in them.
- **Business analyst:** writes functional requirements under each epic with acceptance criteria.
- **QA analyst:** writes test cases linked to requirements, adds ordered steps, runs tests.

## Login and roles

- Local email/password accounts (no account self-registration); roles are per project, one of
  manager, business analyst or QA analyst, assigned by a project's manager.
- Every logged-in member sees every screen with the same design; a screen outside their role is
  read-only (a "Read only" badge next to the title, controls hidden, data never hidden).
- A forbidden write is rejected on the server (403), not just hidden in the UI.
- Creating a new project needs being a manager on at least one existing project already; the
  creator becomes that new project's manager.

### Demo accounts (course evaluation only)

All three share the `DEMO_PASSWORD` value set on the deployment.

| Email | Role | Can edit |
|-------|------|----------|
| `pm@traceboard.demo` | Manager | Project (edit, archive, members), epics, sprints |
| `ba@traceboard.demo` | Business analyst | Functional requirements and acceptance criteria |
| `qa@traceboard.demo` | QA analyst | Test cases, steps, test runs and step results |

## Rules (agreed with the vibe-coder)

- **Archive:** archived projects are read-only and hidden by default.
- **Priority:** High / Medium / Low.
- **Test status** (latest run): any step Failed → Failed; all steps Passed → Passed; otherwise Not run.
- **Requirement status:** any test Failed → Failed; all tests Passed and at least one exists → Verified;
  otherwise Waiting for tests. Failed always wins.
- **Sprint:** Planned → Active → Closed; a closed sprint is read-only.
- **Live status:** a QA result shows on the requirement and sprint without manual refresh.
- **AI (optional):** the user accepts or rejects; nothing is saved automatically.
- **Language:** UI in Turkish by default, English optional.
- **Look:** follows the vibe-coder's mockup: left sidebar with icons, dashboard with count cards,
  progress and result panels; light theme; status always has a text label.
- If the course publishes an official FR list, follow its numbering and wording.

## Out of scope (for now)

- Evidence attachments, AI features (optional, after the required features).
