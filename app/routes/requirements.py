"""Functional requirements (FR-05..08)."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_session
from app.derive import REQUIREMENT_RUNS, status_of
from app.models import PRIORITIES, Epic, Requirement, Sprint
from app.status import REQUIREMENT_STATUSES
from app.web import (
    clean,
    clean_priority,
    get_in_project,
    get_project,
    redirect,
    render,
    require,
    writable_project,
)

router = APIRouter(prefix="/projects/{project_id}/requirements")


def project_epics(session: Session, project_id: int):
    query = select(Epic).where(Epic.project_id == project_id).order_by(Epic.id)
    return session.scalars(query).all()


def get_requirement(session: Session, requirement_id: int, project_id: int) -> Requirement:
    requirement = session.get(Requirement, requirement_id)
    if requirement is None or requirement.epic.project_id != project_id:
        raise HTTPException(404)
    return requirement


@router.get("")
def requirement_list(
    request: Request,
    project_id: int,
    epic: str = "",
    priority: str = "",
    status: str = "",
    sprint: str = "",
    session: Session = Depends(get_session),
):
    project = get_project(session, project_id)
    query = (
        select(Requirement)
        .join(Requirement.epic)
        .where(Epic.project_id == project.id)
        .options(selectinload(Requirement.epic), REQUIREMENT_RUNS)
        .order_by(Requirement.id)
    )
    # Empty string means "All" in the filter form.
    if epic.isdecimal():
        query = query.where(Requirement.epic_id == int(epic))
    if priority in PRIORITIES:
        query = query.where(Requirement.priority == priority)
    if sprint.isdecimal():
        query = query.where(Requirement.sprints.any(Sprint.id == int(sprint)))
    requirements = session.scalars(query).all()
    # Status is derived, not stored, so it is filtered after loading.
    if status in REQUIREMENT_STATUSES:
        requirements = [r for r in requirements if status_of(r) == status]
    sprints = select(Sprint).where(Sprint.project_id == project.id).order_by(Sprint.id)
    return render(
        request,
        "requirements.html",
        session,
        project,
        requirements=requirements,
        sprints=session.scalars(sprints).all(),
        statuses=REQUIREMENT_STATUSES,
        selected_status=status,
        selected_sprint=sprint,
        epics=project_epics(session, project.id),
        selected_epic=epic,
        selected_priority=priority,
    )


def requirement_form(request, session, project, requirement, values, error=False):
    return render(
        request,
        "requirement_form.html",
        session,
        project,
        422 if error else 200,
        requirement=requirement,
        epics=project_epics(session, project.id),
        values=values,
        error=error,
    )


def form_values(
    epic_id: int = Form(...),
    title: str = Form(""),
    description: str = Form(""),
    acceptance_criteria: str = Form(""),
    priority: str = Form("medium"),
) -> dict:
    return {
        "epic_id": epic_id,
        "title": clean(title, 200),
        "description": clean(description),
        "acceptance_criteria": clean(acceptance_criteria),
        "priority": clean_priority(priority),
    }


@router.get("/new")
def new_requirement(
    request: Request,
    project_id: int,
    epic: int = 0,
    session: Session = Depends(get_session),
    _: None = Depends(require("requirement.write")),
):
    project = writable_project(session, project_id)
    values = {"epic_id": epic, "priority": "medium"}
    return requirement_form(request, session, project, None, values)


@router.post("")
def create_requirement(
    request: Request,
    project_id: int,
    values: dict = Depends(form_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("requirement.write")),
):
    project = writable_project(session, project_id)
    get_in_project(session, Epic, values["epic_id"], project.id)
    if not values["title"] or not values["acceptance_criteria"]:
        return requirement_form(request, session, project, None, values, error=True)
    requirement = Requirement(**values)
    session.add(requirement)
    session.commit()
    return redirect(f"/projects/{project.id}/requirements/{requirement.id}")


@router.get("/{requirement_id}")
def requirement_detail(
    request: Request, project_id: int, requirement_id: int, session: Session = Depends(get_session)
):
    project = get_project(session, project_id)
    requirement = get_requirement(session, requirement_id, project.id)
    return render(request, "requirement.html", session, project, requirement=requirement)


@router.get("/{requirement_id}/edit")
def edit_requirement(
    request: Request,
    project_id: int,
    requirement_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("requirement.write")),
):
    project = writable_project(session, project_id)
    requirement = get_requirement(session, requirement_id, project.id)
    fields = ("epic_id", "title", "description", "acceptance_criteria", "priority")
    values = {key: getattr(requirement, key) for key in fields}
    return requirement_form(request, session, project, requirement, values)


@router.post("/{requirement_id}/edit")
def update_requirement(
    request: Request,
    project_id: int,
    requirement_id: int,
    values: dict = Depends(form_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("requirement.write")),
):
    project = writable_project(session, project_id)
    requirement = get_requirement(session, requirement_id, project.id)
    get_in_project(session, Epic, values["epic_id"], project.id)
    if not values["title"] or not values["acceptance_criteria"]:
        return requirement_form(request, session, project, requirement, values, error=True)
    for key, value in values.items():
        setattr(requirement, key, value)
    session.commit()
    return redirect(f"/projects/{project.id}/requirements/{requirement.id}")


@router.post("/{requirement_id}/delete")
def delete_requirement(
    project_id: int,
    requirement_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("requirement.write")),
):
    writable_project(session, project_id)
    requirement = get_requirement(session, requirement_id, project_id)
    session.delete(requirement)
    session.commit()
    return redirect(f"/projects/{project_id}/requirements")
