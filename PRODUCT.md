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

- Login and roles, evidence attachments, AI features (optional, after the required features).
