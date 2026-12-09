"""Permission matrix, login/logout, and seed idempotency."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import db, permissions
from app.auth import hash_password, verify_password
from app.models import Epic, Project, ProjectMember, Requirement, TestRun, User
from app.seed import DEMO_USERS, seed
from tests.conftest import BA_EMAIL, MANAGER_EMAIL, PASSWORD, QA_EMAIL, login, seed_project

ROLES = ("manager", "business_analyst", "qa_analyst")


def post(client, url, **data):
    return client.post(url, data=data, follow_redirects=False)


@pytest.mark.parametrize(
    "action, allowed_role",
    [
        ("project.write", "manager"),
        ("epic.write", "manager"),
        ("sprint.write", "manager"),
        ("requirement.write", "business_analyst"),
        ("test.write", "qa_analyst"),
        ("step.write", "qa_analyst"),
        ("run.write", "qa_analyst"),
    ],
)
def test_permission_matrix_allows_only_its_role(action, allowed_role):
    for role in ROLES:
        assert permissions.allowed(role, action) == (role == allowed_role)
    assert permissions.allowed(None, action) is False


def test_password_hash_is_not_the_plain_password_and_verifies():
    hashed = hash_password("correct horse battery staple")
    assert hashed != "correct horse battery staple"
    assert verify_password("correct horse battery staple", hashed)
    assert not verify_password("wrong", hashed)


def test_unauthenticated_html_request_redirects_to_login(client):
    response = client.get("/dashboard", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login?next=")


def test_unauthenticated_htmx_request_gets_401(client):
    response = client.get("/dashboard", headers={"HX-Request": "true"})
    assert response.status_code == 401


def test_wrong_password_shows_generic_error_and_keeps_email(client):
    seed_project()
    response = client.post(
        "/login", data={"email": MANAGER_EMAIL, "password": "nope"}, follow_redirects=False
    )
    assert response.status_code == 401
    assert "E-posta veya şifre hatalı" in response.text
    assert MANAGER_EMAIL in response.text


def test_unknown_email_shows_the_same_generic_error(client):
    response = client.post("/login", data={"email": "nobody@test.local", "password": "x"})
    assert response.status_code == 401


def test_login_then_logout(client):
    seed_project()
    login(client, MANAGER_EMAIL)
    assert client.get("/dashboard").status_code == 200
    assert client.post("/logout", follow_redirects=False).status_code == 303
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_next_cannot_redirect_off_site(client):
    seed_project()
    response = client.post(
        "/login",
        data={"email": MANAGER_EMAIL, "password": PASSWORD, "next": "https://evil.example/steal"},
        follow_redirects=False,
    )
    assert response.headers["location"] == "/dashboard"


def test_next_protocol_relative_is_rejected(client):
    seed_project()
    response = client.post(
        "/login",
        data={"email": MANAGER_EMAIL, "password": PASSWORD, "next": "//evil.example"},
        follow_redirects=False,
    )
    assert response.headers["location"] == "/dashboard"


def test_next_relative_path_is_honored(client):
    seed_project()
    response = client.post(
        "/login",
        data={"email": MANAGER_EMAIL, "password": PASSWORD, "next": "/projects"},
        follow_redirects=False,
    )
    assert response.headers["location"] == "/projects"


def test_qa_deleting_a_requirement_is_forbidden(client):
    project_id = seed_project()
    with Session(db.get_engine()) as session:
        epic = Epic(project_id=project_id, title="E", priority="medium")
        session.add(epic)
        session.flush()
        requirement = Requirement(
            epic_id=epic.id, title="R", acceptance_criteria="ok", priority="medium"
        )
        session.add(requirement)
        session.commit()
        requirement_id = requirement.id
    login(client, QA_EMAIL)
    url = f"/projects/{project_id}/requirements/{requirement_id}/delete"
    assert post(client, url).status_code == 403


def test_business_analyst_editing_an_epic_is_forbidden(client):
    project_id = seed_project()
    with Session(db.get_engine()) as session:
        epic = Epic(project_id=project_id, title="E", priority="medium")
        session.add(epic)
        session.commit()
        epic_id = epic.id
    login(client, BA_EMAIL)
    url = f"/projects/{project_id}/epics/{epic_id}/edit"
    assert post(client, url, title="x", priority="low").status_code == 403


def test_manager_setting_a_step_result_is_forbidden(client):
    project_id = seed_project()
    login(client, QA_EMAIL)
    post(client, f"/projects/{project_id}/tests", title="T")
    post(client, f"/projects/{project_id}/tests/1/steps", action="a", expected="b")
    post(client, f"/projects/{project_id}/tests/1/runs", tester="Ada")
    with Session(db.get_engine()) as session:
        run = session.scalars(select(TestRun)).first()
        run_id, result_id = run.id, run.results[0].id
    login(client, MANAGER_EMAIL)
    url = f"/projects/{project_id}/runs/{run_id}/results/{result_id}"
    assert post(client, url, result="passed", comment="").status_code == 403


def test_manager_can_add_and_remove_a_member(client):
    project_id = seed_project()
    login(client, MANAGER_EMAIL)
    with Session(db.get_engine()) as session:
        extra = User(
            email="extra@test.local", full_name="Extra", password_hash=hash_password(PASSWORD)
        )
        session.add(extra)
        session.commit()
        extra_id = extra.id
    response = post(client, f"/projects/{project_id}/members", user_id=extra_id, role="qa_analyst")
    assert response.status_code == 303
    with Session(db.get_engine()) as session:
        assert session.get(ProjectMember, (project_id, extra_id)).role == "qa_analyst"
    assert post(client, f"/projects/{project_id}/members/{extra_id}/remove").status_code == 303
    with Session(db.get_engine()) as session:
        assert session.get(ProjectMember, (project_id, extra_id)) is None


def test_non_manager_cannot_manage_members(client):
    project_id = seed_project()
    login(client, QA_EMAIL)
    assert client.get(f"/projects/{project_id}/members").status_code == 403


def test_seed_is_idempotent(client, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "demo-pass-for-tests")
    with Session(db.get_engine()) as session:
        seed(session)
        seed(session)
        assert session.scalar(select(func.count()).select_from(User)) == len(DEMO_USERS)
        projects = session.scalars(select(Project).where(Project.name == "Demo Project")).all()
        assert len(projects) == 1


def test_seed_skips_without_demo_password(client, monkeypatch):
    monkeypatch.delenv("DEMO_PASSWORD", raising=False)
    with Session(db.get_engine()) as session:
        seed(session)
        assert session.scalar(select(func.count()).select_from(User)) == 0
