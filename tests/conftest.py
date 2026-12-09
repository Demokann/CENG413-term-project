import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

# CI points TEST_DATABASE_URL at PostgreSQL; locally an in-memory database is enough.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "sqlite://")
os.environ.setdefault("SESSION_SECRET", "test-session-secret-not-for-production-use")

from app.auth import hash_password  # noqa: E402
from app.db import get_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, Project, ProjectMember, User  # noqa: E402

PASSWORD = "testpass123"
MANAGER_EMAIL = "manager@test.local"
BA_EMAIL = "ba@test.local"
QA_EMAIL = "qa@test.local"
ROLE_EMAILS = {
    "manager": MANAGER_EMAIL,
    "business_analyst": BA_EMAIL,
    "qa_analyst": QA_EMAIL,
}


@pytest.fixture
def client():
    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:
        yield test_client


def login(client, email, password=PASSWORD):
    """Log in with the test client (its cookie jar carries the session afterwards)."""
    response = client.post(
        "/login", data={"email": email, "password": password}, follow_redirects=False
    )
    assert response.status_code == 303, response.text
    return client


def seed_project(name="Demo") -> int:
    """Create a project directly via the ORM, with one user per role as a member.

    Bypasses the HTTP "must already be a manager somewhere" gate on POST /projects,
    which would otherwise make every test need a pre-existing project to bootstrap from.
    """
    with Session(get_engine()) as session:
        project = Project(name=name)
        session.add(project)
        session.flush()
        for role, email in ROLE_EMAILS.items():
            user = session.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email,
                    full_name=email.split("@")[0],
                    password_hash=hash_password(PASSWORD),
                )
                session.add(user)
                session.flush()
            session.add(ProjectMember(project_id=project.id, user_id=user.id, role=role))
        session.commit()
        return project.id
