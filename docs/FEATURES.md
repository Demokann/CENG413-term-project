# Features

> Thin capability index for agents — **one line per capability**.
> New or changed capability → add/update one row in the same change-set as the code.
> `ssot` = the code path that is the source of truth (not a doc essay).
> Summaries may use the product language; ids, headers and status values stay English.

| id | status | summary | path | depends_on | conflicts_with | ssot |
|----|--------|---------|------|------------|----------------|------|
| UI-01 | shipped | Dashboard: counts, requirement progress, sprint progress, recent runs | /dashboard | FR-22 | — | app/routes/dashboard.py |
| FR-01 | shipped | Create a project | /projects/new | — | — | app/routes/projects.py |
| FR-02 | shipped | Edit a project | /projects/{id}/edit | FR-01 | — | app/routes/projects.py |
| FR-03 | shipped | Archive a project (read-only, hidden by default) | /projects/{id}/archive | FR-01 | — | app/web.py |
| FR-04 | shipped | Create and edit epics with priority | /projects/{id}/epics | FR-01 | — | app/routes/projects.py |
| FR-05 | shipped | Create a requirement with acceptance criteria | …/requirements/new | FR-04 | — | app/routes/requirements.py |
| FR-06 | shipped | Edit a requirement | …/requirements/{id}/edit | FR-05 | — | app/routes/requirements.py |
| FR-07 | shipped | Filter requirements by epic, priority, status, sprint | …/requirements | FR-05, FR-21 | — | app/routes/requirements.py |
| FR-08 | shipped | Linked test cases of a requirement and latest results | …/requirements/{id} | FR-11, FR-18 | — | app/templates/requirement.html |
| FR-09 | shipped | Create a test case | …/tests/new | FR-01 | — | app/routes/tests.py |
| FR-10 | shipped | Edit a test case | …/tests/{id}/edit | FR-09 | — | app/routes/tests.py |
| FR-11 | shipped | Link a test case to requirements | …/tests/{id}/edit | FR-05, FR-09 | — | app/routes/tests.py |
| FR-12 | shipped | Add, edit, delete, reorder test steps | …/tests/{id}/steps | FR-09 | — | app/routes/tests.py |
| FR-13 | shipped | Copy a test case with steps and links | …/tests/{id}/copy | FR-12 | — | app/routes/tests.py |
| FR-14 | shipped | Create a sprint (name, goal, dates) | …/sprints/new | FR-01 | — | app/routes/sprints.py |
| FR-15 | shipped | Add requirements to a sprint | …/sprints/{id} | FR-14 | — | app/routes/sprints.py |
| FR-16 | shipped | Remove requirements from a sprint | …/sprints/{id} | FR-14 | — | app/routes/sprints.py |
| FR-17 | shipped | Sprint states Planned → Active → Closed (closed is read-only) | …/sprints/{id}/state | FR-14 | — | app/routes/sprints.py |
| FR-18 | shipped | Start a test run | …/tests/{id}/runs | FR-12 | — | app/routes/runs.py |
| FR-19 | shipped | Step result Passed/Failed/Blocked/Not run + comment | …/runs/{id} | FR-18 | — | app/routes/runs.py |
| FR-20 | shipped | Derive test status | — | FR-19 | — | app/status.py |
| FR-21 | shipped | Derive requirement status | — | FR-20 | — | app/status.py |
| FR-22 | shipped | Derived status on requirement and sprint views, refreshed by polling | — | FR-21 | — | app/derive.py |
| FR-23 | shipped | Live sprint board (htmx polling every 4 s) | …/board | FR-22 | — | app/routes/sprints.py |
| FR-24 | shipped | Run history; latest run counts | …/results | FR-18 | — | app/routes/runs.py |
| FR-25 | shipped | Public landing page | / | — | — | app/routes/public.py |
| FR-26 | shipped | Local login / logout, signed session cookie | /login | — | — | app/auth.py, app/routes/public.py |
| FR-27 | shipped | Per-project roles; server-enforced permission matrix + read-only UI | app/permissions.py | FR-26 | — | app/permissions.py, app/web.py |
| FR-28 | shipped | Manage project members and their roles (manager) | …/members | FR-01, FR-26 | — | app/routes/projects.py |
| FR-29 | shipped | Delete a requirement (business analyst) | …/requirements/{id}/delete | FR-05, FR-27 | — | app/routes/requirements.py |
| FR-30 | shipped | Delete a test case (QA analyst) | …/tests/{id}/delete | FR-09, FR-27 | — | app/routes/tests.py |

## Status values

`planned` · `wip` · `shipped` · `deprecated`

`shipped` = in code and tested; the app is not deployed yet.
