"""Projects (FR-01..03) and epics (FR-04)."""

from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Epic, Project
from app.web import (
    clean,
    clean_priority,
    get_in_project,
    get_project,
    redirect,
    render,
    writable_project,
)

router = APIRouter()


@router.get("/")
def project_list(request: Request, archived: bool = False, session: Session = Depends(get_session)):
    query = select(Project).order_by(Project.name)
    if not archived:
        query = query.where(Project.archived.is_(False))
    projects = session.scalars(query).all()
    return render(request, "projects.html", session, projects=projects, show_archived=archived)


@router.get("/go")
def go(project_id: int):
    return redirect(f"/projects/{project_id}/epics")


def project_form(request, session, project, values, error=False):
    status = 422 if error else 200
    return render(
        request, "project_form.html", session, project, status, values=values, error=error
    )


def project_values(name: str = Form(""), description: str = Form("")) -> dict:
    return {"name": clean(name, 200), "description": clean(description)}


@router.get("/projects/new")
def new_project(request: Request, session: Session = Depends(get_session)):
    return project_form(request, session, None, {})


@router.post("/projects")
def create_project(
    request: Request,
    values: dict = Depends(project_values),
    session: Session = Depends(get_session),
):
    if not values["name"]:
        return project_form(request, session, None, values, error=True)
    project = Project(**values)
    session.add(project)
    session.commit()
    return redirect(f"/projects/{project.id}/epics")


@router.get("/projects/{project_id}/edit")
def edit_project(request: Request, project_id: int, session: Session = Depends(get_session)):
    project = writable_project(session, project_id)
    values = {"name": project.name, "description": project.description}
    return project_form(request, session, project, values)


@router.post("/projects/{project_id}/edit")
def update_project(
    request: Request,
    project_id: int,
    values: dict = Depends(project_values),
    session: Session = Depends(get_session),
):
    project = writable_project(session, project_id)
    if not values["name"]:
        return project_form(request, session, project, values, error=True)
    project.name, project.description = values["name"], values["description"]
    session.commit()
    return redirect(f"/projects/{project.id}/epics")


@router.post("/projects/{project_id}/archive")
def archive_project(
    project_id: int, confirm: str = Form(...), session: Session = Depends(get_session)
):
    writable_project(session, project_id).archived = True
    session.commit()
    return redirect("/?archived=true")


@router.get("/projects/{project_id}/epics")
def epic_list(request: Request, project_id: int, session: Session = Depends(get_session)):
    project = get_project(session, project_id)
    query = select(Epic).where(Epic.project_id == project.id).order_by(Epic.id)
    return render(request, "epics.html", session, project, epics=session.scalars(query).all())


def epic_form(request, session, project, epic, values, error=False):
    status = 422 if error else 200
    return render(
        request, "epic_form.html", session, project, status, epic=epic, values=values, error=error
    )


def epic_values(
    title: str = Form(""), description: str = Form(""), priority: str = Form("medium")
) -> dict:
    return {
        "title": clean(title, 200),
        "description": clean(description),
        "priority": clean_priority(priority),
    }


@router.get("/projects/{project_id}/epics/new")
def new_epic(request: Request, project_id: int, session: Session = Depends(get_session)):
    project = writable_project(session, project_id)
    return epic_form(request, session, project, None, {"priority": "medium"})


@router.post("/projects/{project_id}/epics")
def create_epic(
    request: Request,
    project_id: int,
    values: dict = Depends(epic_values),
    session: Session = Depends(get_session),
):
    project = writable_project(session, project_id)
    if not values["title"]:
        return epic_form(request, session, project, None, values, error=True)
    session.add(Epic(project_id=project.id, **values))
    session.commit()
    return redirect(f"/projects/{project.id}/epics")


@router.get("/projects/{project_id}/epics/{epic_id}/edit")
def edit_epic(
    request: Request, project_id: int, epic_id: int, session: Session = Depends(get_session)
):
    project = writable_project(session, project_id)
    epic = get_in_project(session, Epic, epic_id, project.id)
    values = {"title": epic.title, "description": epic.description, "priority": epic.priority}
    return epic_form(request, session, project, epic, values)


@router.post("/projects/{project_id}/epics/{epic_id}/edit")
def update_epic(
    request: Request,
    project_id: int,
    epic_id: int,
    values: dict = Depends(epic_values),
    session: Session = Depends(get_session),
):
    project = writable_project(session, project_id)
    epic = get_in_project(session, Epic, epic_id, project.id)
    if not values["title"]:
        return epic_form(request, session, project, epic, values, error=True)
    for key, value in values.items():
        setattr(epic, key, value)
    session.commit()
    return redirect(f"/projects/{project.id}/epics")
