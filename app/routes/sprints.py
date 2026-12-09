"""Sprints (FR-14..17), derived status on the sprint view (FR-22) and the board (FR-23)."""

from datetime import date

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.derive import REQUIREMENT_RUNS, status_of
from app.models import Epic, Requirement, Sprint
from app.status import REQUIREMENT_STATUSES
from app.web import clean, get_in_project, get_project, redirect, render, require, writable_project

router = APIRouter(prefix="/projects/{project_id}")

NEXT_STATE = {"planned": "active", "active": "closed"}


def project_sprints(session: Session, project_id: int):
    query = select(Sprint).where(Sprint.project_id == project_id).order_by(Sprint.id)
    return session.scalars(query).all()


def project_requirements(session: Session, project_id: int):
    query = (
        select(Requirement)
        .join(Requirement.epic)
        .where(Epic.project_id == project_id)
        .options(REQUIREMENT_RUNS)
        .order_by(Requirement.id)
    )
    return session.scalars(query).all()


def open_sprint(session: Session, project_id: int, sprint_id: int) -> Sprint:
    """Every sprint write goes through here: a closed sprint is read-only (FR-17)."""
    writable_project(session, project_id)
    sprint = get_in_project(session, Sprint, sprint_id, project_id)
    if sprint.state == "closed":
        raise HTTPException(409)
    return sprint


@router.get("/sprints")
def sprint_list(request: Request, project_id: int, session: Session = Depends(get_session)):
    project = get_project(session, project_id)
    sprints = project_sprints(session, project.id)
    return render(request, "sprints.html", session, project, sprints=sprints)


def sprint_form(request, session, project, values, error=""):
    status = 422 if error else 200
    return render(request, "sprint_form.html", session, project, status, values=values, error=error)


@router.get("/sprints/new")
def new_sprint(
    request: Request,
    project_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("sprint.write")),
):
    return sprint_form(request, session, writable_project(session, project_id), {})


def parse_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


@router.post("/sprints")
def create_sprint(
    request: Request,
    project_id: int,
    name: str = Form(""),
    goal: str = Form(""),
    start_date: str = Form(""),
    end_date: str = Form(""),
    session: Session = Depends(get_session),
    _: None = Depends(require("sprint.write")),
):
    project = writable_project(session, project_id)
    values = {
        "name": clean(name, 200),
        "goal": clean(goal),
        "start_date": start_date,
        "end_date": end_date,
    }
    start, end = parse_date(start_date), parse_date(end_date)
    if not values["name"] or not start or not end:
        return sprint_form(request, session, project, values, "error.required")
    if end < start:
        return sprint_form(request, session, project, values, "error.dates")
    sprint = Sprint(
        project_id=project.id,
        name=values["name"],
        goal=values["goal"],
        start_date=start,
        end_date=end,
    )
    session.add(sprint)
    session.commit()
    return redirect(f"/projects/{project.id}/sprints/{sprint.id}")


@router.get("/sprints/{sprint_id}")
def sprint_detail(
    request: Request, project_id: int, sprint_id: int, session: Session = Depends(get_session)
):
    project = get_project(session, project_id)
    sprint = get_in_project(session, Sprint, sprint_id, project.id)
    requirements = project_requirements(session, project.id)
    inside = {r.id for r in sprint.requirements}
    return render(
        request,
        "sprint.html",
        session,
        project,
        sprint=sprint,
        available=[r for r in requirements if r.id not in inside],
        next_state=NEXT_STATE.get(sprint.state),
    )


@router.post("/sprints/{sprint_id}/requirements")
def add_requirements(
    project_id: int,
    sprint_id: int,
    requirement_ids: list[int] = Form([]),
    session: Session = Depends(get_session),
    _: None = Depends(require("sprint.write")),
):
    sprint = open_sprint(session, project_id, sprint_id)
    known = {r.id: r for r in project_requirements(session, project_id)}
    if not set(requirement_ids) <= known.keys():
        raise HTTPException(422)
    present = {r.id for r in sprint.requirements}
    sprint.requirements.extend(known[i] for i in set(requirement_ids) - present)
    session.commit()
    return redirect(f"/projects/{project_id}/sprints/{sprint_id}")


@router.post("/sprints/{sprint_id}/requirements/{requirement_id}/remove")
def remove_requirement(
    project_id: int,
    sprint_id: int,
    requirement_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("sprint.write")),
):
    sprint = open_sprint(session, project_id, sprint_id)
    sprint.requirements = [r for r in sprint.requirements if r.id != requirement_id]
    session.commit()
    return redirect(f"/projects/{project_id}/sprints/{sprint_id}")


@router.post("/sprints/{sprint_id}/state")
def change_state(
    project_id: int,
    sprint_id: int,
    state: str = Form(...),
    session: Session = Depends(get_session),
    _: None = Depends(require("sprint.write")),
):
    sprint = open_sprint(session, project_id, sprint_id)
    if state != NEXT_STATE[sprint.state]:  # only Planned -> Active -> Closed
        raise HTTPException(422)
    sprint.state = state
    session.commit()
    return redirect(f"/projects/{project_id}/sprints/{sprint_id}")


@router.get("/board")
def board(
    request: Request, project_id: int, sprint: int = 0, session: Session = Depends(get_session)
):
    project = get_project(session, project_id)
    sprints = project_sprints(session, project.id)
    if sprint:
        selected = get_in_project(session, Sprint, sprint, project.id)
    else:
        active = [s for s in sprints if s.state == "active"]
        selected = (active or sprints or [None])[-1]
    columns = {status: [] for status in REQUIREMENT_STATUSES}
    for requirement in selected.requirements if selected else []:
        columns[status_of(requirement)].append(requirement)
    return render(
        request,
        "board.html",
        session,
        project,
        sprints=sprints,
        selected=selected,
        columns=columns,
    )
