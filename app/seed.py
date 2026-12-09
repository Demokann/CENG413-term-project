"""Idempotent demo data: `python -m app.seed`, also run once by the container at startup.

Creates the 3 demo users (if DEMO_PASSWORD is set) and one demo project with them as
members, an epic, two requirements, two test cases with steps and a sprint -- so the full
demo flow can be tried right away. Safe to run more than once.
"""

import logging
import os
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.db import get_engine
from app.models import (
    Epic,
    Project,
    ProjectMember,
    Requirement,
    Sprint,
    TestCase,
    TestStep,
    User,
)

log = logging.getLogger("traceboard.seed")

DEMO_USERS = [
    ("pm@traceboard.demo", "Demo Manager", "manager"),
    ("ba@traceboard.demo", "Demo Analyst", "business_analyst"),
    ("qa@traceboard.demo", "Demo QA", "qa_analyst"),
]

DEMO_PROJECT_NAME = "Demo Project"


def seed_users(session: Session, password: str) -> dict[str, User]:
    users: dict[str, User] = {}
    for email, full_name, role in DEMO_USERS:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, full_name=full_name, password_hash=hash_password(password))
            session.add(user)
            session.flush()
        users[role] = user
    session.commit()
    return users


def seed_demo_project(session: Session, users: dict[str, User]) -> None:
    if session.scalar(select(Project).where(Project.name == DEMO_PROJECT_NAME)) is not None:
        return
    project = Project(name=DEMO_PROJECT_NAME, description="Seed project for course evaluation.")
    session.add(project)
    session.flush()
    for role, user in users.items():
        session.add(ProjectMember(project_id=project.id, user_id=user.id, role=role))

    epic = Epic(project_id=project.id, title="Authentication", priority="high")
    session.add(epic)
    session.flush()

    req1 = Requirement(
        epic_id=epic.id,
        title="Sign in with email and password",
        acceptance_criteria="A user with a valid email and password can sign in.",
        priority="high",
    )
    req2 = Requirement(
        epic_id=epic.id,
        title="Sign out",
        acceptance_criteria="A signed-in user can sign out and loses access to protected pages.",
        priority="medium",
    )
    session.add_all([req1, req2])
    session.flush()

    test1 = TestCase(
        project_id=project.id,
        title="Successful login",
        requirements=[req1],
        steps=[
            TestStep(position=1, action="Open the login page", expected="The login form is shown"),
            TestStep(
                position=2,
                action="Enter a valid email and password, submit",
                expected="Redirected to the dashboard",
            ),
        ],
    )
    test2 = TestCase(
        project_id=project.id,
        title="Logout clears the session",
        requirements=[req2],
        steps=[
            TestStep(
                position=1, action="While signed in, click Logout", expected="Redirected to /"
            ),
            TestStep(
                position=2,
                action="Visit a protected page",
                expected="Redirected to the login page",
            ),
        ],
    )
    session.add_all([test1, test2])

    sprint = Sprint(
        project_id=project.id,
        name="Sprint 1",
        goal="Ship local login.",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=14),
        state="planned",
        requirements=[req1, req2],
    )
    session.add(sprint)
    session.commit()


def seed(session: Session) -> None:
    password = os.environ.get("DEMO_PASSWORD")
    if not password:
        log.warning("DEMO_PASSWORD is not set; skipping demo user and demo project creation")
        return
    users = seed_users(session, password)
    seed_demo_project(session, users)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with Session(get_engine()) as db_session:
        seed(db_session)
