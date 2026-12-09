"""Sprint, execution and board behaviour, including the demo scenario."""

from sqlalchemy.orm import Session

from app import db
from app.derive import status_of
from app.models import Requirement, Sprint, TestRun
from tests.conftest import BA_EMAIL, MANAGER_EMAIL, QA_EMAIL, login, seed_project

DATES = {"start_date": "2026-12-01", "end_date": "2026-12-14"}


def post(client, url, **data):
    return client.post(url, data=data, follow_redirects=False)


def setup(client):
    """Project 1, seeded through a sprint, ending with the manager logged in."""
    project_id = seed_project()
    login(client, MANAGER_EMAIL)
    post(client, f"/projects/{project_id}/epics", title="Login", priority="high")
    login(client, BA_EMAIL)
    post(
        client,
        f"/projects/{project_id}/requirements",
        epic_id=1,
        title="Sign in",
        acceptance_criteria="ok",
        priority="high",
    )
    login(client, QA_EMAIL)
    post(client, f"/projects/{project_id}/tests", title="Happy path", requirement_ids=[1])
    post(client, f"/projects/{project_id}/tests/1/steps", action="open", expected="form")
    post(client, f"/projects/{project_id}/tests/1/steps", action="submit", expected="home")
    login(client, MANAGER_EMAIL)
    post(client, f"/projects/{project_id}/sprints", name="Sprint 1", **DATES)
    post(client, f"/projects/{project_id}/sprints/1/requirements", requirement_ids=[1])


def current_status():
    with Session(db.get_engine()) as session:
        return status_of(session.get(Requirement, 1))


def results(run_id):
    with Session(db.get_engine()) as session:
        return [(r.id, r.action, r.result) for r in session.get(TestRun, run_id).results]


def column(client, name):
    """HTML of one board column."""
    html = client.get("/projects/1/board").text
    return html.split(f'class="column column-{name}"')[1].split("</section>")[0]


def set_result(client, run_id, index, value):
    step = results(run_id)[index][0]
    return post(client, f"/projects/1/runs/{run_id}/results/{step}", result=value, comment="c")


def test_demo_scenario_updates_the_board(client):
    setup(client)
    assert "REQ-1" in column(client, "waiting")
    login(client, QA_EMAIL)
    assert post(client, "/projects/1/tests/1/runs", tester="Ada").status_code == 303
    set_result(client, 1, 0, "failed")
    assert "REQ-1" in column(client, "failed")
    assert "REQ-1" not in column(client, "waiting")

    post(client, "/projects/1/tests/1/runs", tester="Ada")  # re-run
    assert current_status() == "waiting"
    set_result(client, 2, 0, "passed")
    set_result(client, 2, 1, "passed")
    assert "REQ-1" in column(client, "verified")
    assert "100%" in client.get("/dashboard").text


def test_history_is_kept_and_old_runs_are_read_only(client):
    setup(client)
    login(client, QA_EMAIL)
    post(client, "/projects/1/tests/1/runs", tester="Ada")
    post(client, "/projects/1/tests/1/steps/1", action="changed", expected="x")
    post(client, "/projects/1/tests/1/runs", tester="Grace")
    assert [r[1] for r in results(1)] == ["open", "submit"]
    assert [r[1] for r in results(2)] == ["changed", "submit"]
    assert set_result(client, 1, 0, "passed").status_code == 409
    history = client.get("/projects/1/results").text
    assert "Ada" in history and "Grace" in history


def test_run_needs_a_tester_and_steps(client):
    setup(client)
    login(client, QA_EMAIL)
    assert post(client, "/projects/1/tests/1/runs", tester=" ").status_code == 422
    post(client, "/projects/1/tests", title="empty")
    assert post(client, "/projects/1/tests/2/runs", tester="Ada").status_code == 422


def test_invalid_result_is_rejected(client):
    setup(client)
    login(client, QA_EMAIL)
    post(client, "/projects/1/tests/1/runs", tester="Ada")
    assert set_result(client, 1, 0, "great").status_code == 422


def test_sprint_dates_are_checked(client):
    setup(client)
    bad = {"start_date": "2026-12-10", "end_date": "2026-12-01"}
    assert post(client, "/projects/1/sprints", name="x", **bad).status_code == 422


def test_sprint_states_and_closed_is_read_only(client):
    setup(client)
    state = "/projects/1/sprints/1/state"
    assert post(client, state, state="closed").status_code == 422  # cannot skip Active
    assert post(client, state, state="active").status_code == 303
    assert post(client, state, state="planned").status_code == 422
    assert post(client, state, state="closed").status_code == 303
    remove = "/projects/1/sprints/1/requirements/1/remove"
    assert post(client, remove).status_code == 409
    assert post(client, "/projects/1/sprints/1/requirements").status_code == 409
    assert post(client, state, state="active").status_code == 409


def test_remove_and_filter_by_sprint_and_status(client):
    setup(client)
    url = "/projects/1/requirements"
    assert "Sign in" in client.get(f"{url}?sprint=1&status=waiting").text
    assert "Sign in" not in client.get(f"{url}?status=failed").text
    post(client, "/projects/1/sprints/1/requirements/1/remove")
    assert "Sign in" not in client.get(f"{url}?sprint=1").text
    with Session(db.get_engine()) as session:
        assert session.get(Sprint, 1).requirements == []


def test_new_pages_render(client):
    setup(client)
    login(client, QA_EMAIL)
    post(client, "/projects/1/tests/1/runs", tester="Ada")
    for url in (
        "/dashboard",
        "/projects/1/sprints",
        "/projects/1/sprints/new",
        "/projects/1/sprints/1",
        "/projects/1/board",
        "/projects/1/results",
        "/projects/1/runs/1",
        "/projects/1/tests/1",
        "/projects/1/requirements/1",
    ):
        if url == "/projects/1/sprints/new":
            login(client, MANAGER_EMAIL)
        assert client.get(url).status_code == 200, url


def test_archived_project_blocks_execution(client):
    setup(client)
    login(client, QA_EMAIL)
    post(client, "/projects/1/tests/1/runs", tester="Ada")
    login(client, MANAGER_EMAIL)
    post(client, "/projects/1/archive", confirm="yes")
    login(client, QA_EMAIL)
    assert post(client, "/projects/1/tests/1/runs", tester="Ada").status_code == 409
    assert set_result(client, 1, 0, "passed").status_code == 409
    login(client, MANAGER_EMAIL)
    assert post(client, "/projects/1/sprints", name="x", **DATES).status_code == 409
