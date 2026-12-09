"""Overview page: counts across projects that are not archived."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_session
from app.derive import REQUIREMENT_RUNS, status_of
from app.models import Epic, Project, ProjectMember, Requirement, Sprint, TestCase, TestRun
from app.status import REQUIREMENT_STATUSES
from app.web import current_user, render

router = APIRouter()


@router.get("/dashboard")
def dashboard(request: Request, session: Session = Depends(get_session)):
    user = current_user(request)
    is_member = Project.id.in_(
        select(ProjectMember.project_id).where(ProjectMember.user_id == user.id)
    )
    active = Project.archived.is_(False) & is_member

    def count(query) -> int:
        return session.scalar(query.where(active))

    total = select(func.count())
    counts = {
        "projects": count(total.select_from(Project)),
        "epics": count(total.select_from(Epic).join(Project)),
        "requirements": count(total.select_from(Requirement).join(Epic).join(Project)),
        "tests": count(total.select_from(TestCase).join(Project)),
    }
    requirements = session.scalars(
        select(Requirement).join(Epic).join(Project).where(active).options(REQUIREMENT_RUNS)
    ).all()
    statuses = {requirement.id: status_of(requirement) for requirement in requirements}
    by_status = {s: list(statuses.values()).count(s) for s in REQUIREMENT_STATUSES}
    percent = {s: round(100 * n / len(statuses)) if statuses else 0 for s, n in by_status.items()}

    sprints = session.scalars(
        select(Sprint)
        .join(Project)
        .where(active)
        .options(selectinload(Sprint.requirements))
        .order_by(Sprint.id.desc())
        .limit(5)
    ).all()
    progress = []
    for sprint in sprints:
        done = sum(statuses[r.id] == "verified" for r in sprint.requirements)
        total_in_sprint = len(sprint.requirements)
        progress.append((sprint, round(100 * done / total_in_sprint) if total_in_sprint else 0))

    runs = session.scalars(
        select(TestRun)
        .join(TestCase)
        .join(Project)
        .where(active)
        .options(selectinload(TestRun.results), selectinload(TestRun.test_case))
        .order_by(TestRun.id.desc())
        .limit(5)
    ).all()
    return render(
        request,
        "dashboard.html",
        session,
        counts=counts,
        by_status=by_status,
        percent=percent,
        progress=progress,
        runs=runs,
    )
