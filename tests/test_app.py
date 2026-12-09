import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import db
from app.i18n import STRINGS
from app.models import Epic, Project, ProjectMember, Requirement, TestCase, User
from tests.conftest import BA_EMAIL, MANAGER_EMAIL, QA_EMAIL, login, seed_project


def post(client, url, **data):
    return client.post(url, data=data, follow_redirects=False)


def location_id(response) -> int:
    assert response.status_code == 303, response.text
    return int(response.headers["location"].rstrip("/").split("/")[-1])


def add_member(project_id: int, role: str, email: str) -> None:
    with Session(db.get_engine()) as session:
        user = session.scalar(select(User).where(User.email == email))
        session.add(ProjectMember(project_id=project_id, user_id=user.id, role=role))
        session.commit()


@pytest.fixture
def seeded(client):
    project_id = seed_project()
    login(client, MANAGER_EMAIL)
    post(client, f"/projects/{project_id}/epics", title="Login", priority="high")
    login(client, BA_EMAIL)
    requirement = location_id(
        post(
            client,
            f"/projects/{project_id}/requirements",
            epic_id=1,
            title="Sign in",
            acceptance_criteria="Valid password signs in",
            priority="high",
        )
    )
    login(client, QA_EMAIL)
    test_case = location_id(
        post(
            client,
            f"/projects/{project_id}/tests",
            title="Happy path",
            requirement_ids=[requirement],
        )
    )
    for name in ("first", "second"):
        post(
            client,
            f"/projects/{project_id}/tests/{test_case}/steps",
            action=name,
            expected=f"{name} ok",
        )
    return client


def steps(test_id=1):
    with Session(db.get_engine()) as session:
        return [(s.position, s.action) for s in session.get(TestCase, test_id).steps]


def step_id(action):
    with Session(db.get_engine()) as session:
        return next(s.id for s in session.get(TestCase, 1).steps if s.action == action)


def test_probes(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_readyz_without_database(client, monkeypatch):
    def broken():
        raise RuntimeError("down")

    monkeypatch.setattr("app.main.get_engine", broken)
    assert client.get("/readyz").status_code == 503
    assert client.get("/healthz").status_code == 200


def test_translations_have_the_same_keys():
    assert STRINGS["tr"].keys() == STRINGS["en"].keys()


def test_language_default_query_and_cookie(client):
    """/ is the public landing page; no login needed to see it in either language."""
    assert "Giriş yap" in client.get("/").text
    assert "Login" in client.get("/?lang=en").text
    assert "Login" in client.get("/").text


GET_ROLE = {
    "/projects/new": MANAGER_EMAIL,
    "/projects/1/edit": MANAGER_EMAIL,
    "/projects/1/epics/new": MANAGER_EMAIL,
    "/projects/1/epics/1/edit": MANAGER_EMAIL,
    "/projects/1/requirements/new": BA_EMAIL,
    "/projects/1/requirements/1/edit": BA_EMAIL,
    "/projects/1/tests/new": QA_EMAIL,
    "/projects/1/tests/1/edit": QA_EMAIL,
}


@pytest.mark.parametrize(
    "url",
    [
        "/",
        "/dashboard",
        "/projects",
        "/projects?archived=true",
        "/projects/new",
        "/projects/1/edit",
        "/projects/1/epics",
        "/projects/1/epics/new",
        "/projects/1/epics/1/edit",
        "/projects/1/requirements",
        "/projects/1/requirements?epic=1&priority=high",
        "/projects/1/requirements/new",
        "/projects/1/requirements/1",
        "/projects/1/requirements/1/edit",
        "/projects/1/tests",
        "/projects/1/tests/new",
        "/projects/1/tests/1",
        "/projects/1/tests/1/edit",
        "/projects/1/tests/1/steps?edit=1",
    ],
)
def test_pages_render(seeded, url):
    if url in GET_ROLE:
        login(seeded, GET_ROLE[url])
    assert seeded.get(url).status_code == 200, url


def test_edits_are_saved(seeded):
    login(seeded, MANAGER_EMAIL)
    post(seeded, "/projects/1/edit", name="Renamed")
    post(seeded, "/projects/1/epics/1/edit", title="Auth", priority="low")
    login(seeded, BA_EMAIL)
    post(
        seeded,
        "/projects/1/requirements/1/edit",
        epic_id=1,
        title="Log in",
        acceptance_criteria="x",
        priority="low",
    )
    login(seeded, QA_EMAIL)
    post(seeded, "/projects/1/tests/1/edit", title="Renamed case")
    with Session(db.get_engine()) as session:
        assert session.get(Project, 1).name == "Renamed"
        assert session.get(Epic, 1).priority == "low"
        assert session.get(Requirement, 1).title == "Log in"
        assert session.get(TestCase, 1).title == "Renamed case"
        assert session.get(TestCase, 1).requirements == []


def test_requirement_needs_acceptance_criteria(seeded):
    login(seeded, BA_EMAIL)
    response = post(seeded, "/projects/1/requirements", epic_id=1, title="No criteria")
    assert response.status_code == 422


def test_requirement_filters(seeded):
    assert "Sign in" in seeded.get("/projects/1/requirements?priority=high").text
    assert "Sign in" not in seeded.get("/projects/1/requirements?priority=low").text
    assert "Sign in" in seeded.get("/projects/1/requirements?epic=&priority=").text


def test_requirement_shows_linked_tests(seeded):
    assert "Happy path" in seeded.get("/projects/1/requirements/1").text


def test_requirement_delete_is_ba_only(seeded):
    login(seeded, QA_EMAIL)
    assert post(seeded, "/projects/1/requirements/1/delete").status_code == 403
    login(seeded, BA_EMAIL)
    assert post(seeded, "/projects/1/requirements/1/delete").status_code == 303
    with Session(db.get_engine()) as session:
        assert session.get(Requirement, 1) is None


def test_cannot_reach_across_projects(seeded):
    login(seeded, MANAGER_EMAIL)
    post(seeded, "/projects", name="Other")
    add_member(2, "qa_analyst", QA_EMAIL)
    login(seeded, QA_EMAIL)
    assert post(seeded, "/projects/2/tests", title="x", requirement_ids=[1]).status_code == 422
    assert seeded.get("/projects/2/requirements/1").status_code == 404
    assert seeded.get("/projects/2/tests/1").status_code == 404


def test_steps_edit_reorder_delete(seeded):
    base = "/projects/1/tests/1/steps"
    first, second = step_id("first"), step_id("second")
    post(seeded, f"{base}/{second}/move", direction="up")
    assert steps() == [(1, "second"), (2, "first")]
    post(seeded, f"{base}/{first}", action="changed", expected="ok")
    post(seeded, f"{base}/{second}/delete")
    assert steps() == [(1, "changed")]


def test_htmx_gets_a_partial_in_the_new_order(seeded):
    response = seeded.post(
        f"/projects/1/tests/1/steps/{step_id('second')}/move",
        data={"direction": "up"},
        headers={"HX-Request": "true"},
    )
    assert "<html" not in response.text
    assert response.text.index("second ok") < response.text.index("first ok")


def test_copy_keeps_steps_and_links(seeded):
    copy = location_id(post(seeded, "/projects/1/tests/1/copy"))
    assert steps(copy) == steps(1)
    with Session(db.get_engine()) as session:
        assert [r.id for r in session.get(TestCase, copy).requirements] == [1]


def test_delete_test_case_is_qa_only(seeded):
    login(seeded, BA_EMAIL)
    assert post(seeded, "/projects/1/tests/1/delete").status_code == 403
    login(seeded, QA_EMAIL)
    assert post(seeded, "/projects/1/tests/1/delete").status_code == 303
    with Session(db.get_engine()) as session:
        assert session.get(TestCase, 1) is None


def test_archived_project_is_hidden_and_read_only(seeded):
    login(seeded, MANAGER_EMAIL)
    assert post(seeded, "/projects/1/archive", confirm="yes").status_code == 303
    assert "Demo" not in seeded.get("/projects").text
    assert "Demo" in seeded.get("/projects?archived=true").text
    assert seeded.get("/projects/1/requirements/1").status_code == 200
    for url, data in [
        ("/projects/1/edit", {"name": "x"}),
        ("/projects/1/epics", {"title": "x", "priority": "low"}),
    ]:
        assert seeded.post(url, data=data).status_code == 409, url
    login(seeded, BA_EMAIL)
    assert (
        seeded.post(
            "/projects/1/requirements",
            data={"epic_id": 1, "title": "x", "acceptance_criteria": "y"},
        ).status_code
        == 409
    )
    login(seeded, QA_EMAIL)
    for url, data in [
        ("/projects/1/tests", {"title": "x"}),
        ("/projects/1/tests/1/copy", {}),
        ("/projects/1/tests/1/steps", {"action": "a", "expected": "b"}),
        ("/projects/1/tests/1/steps/1/delete", {}),
    ]:
        assert seeded.post(url, data=data).status_code == 409, url


@pytest.mark.parametrize(
    "headers", [{"Sec-Fetch-Site": "cross-site"}, {"Origin": "https://evil.example"}]
)
def test_cross_site_post_is_rejected(client, headers):
    assert client.post("/projects", data={"name": "x"}, headers=headers).status_code == 403
    with Session(db.get_engine()) as session:
        assert session.scalars(select(Project)).all() == []


def test_dashboard_ignores_archived_projects(seeded):
    assert "<strong>1</strong>" in seeded.get("/dashboard").text
    login(seeded, MANAGER_EMAIL)
    post(seeded, "/projects/1/archive", confirm="yes")
    assert "<strong>1</strong>" not in seeded.get("/dashboard").text


def test_user_text_is_escaped(client):
    seed_project()
    login(client, MANAGER_EMAIL)
    post(client, "/projects", name="<script>alert(1)</script>")
    assert "<script>alert(1)" not in client.get("/projects").text


def test_creating_a_project_requires_being_a_manager_somewhere(client):
    seed_project()
    login(client, QA_EMAIL)
    assert client.get("/projects/new").status_code == 403
    assert post(client, "/projects", name="x").status_code == 403
