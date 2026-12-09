"""Projects (FR-01..03), epics (FR-04) and project membership/roles."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import ROLES, Epic, Project, ProjectMember, User
from app.web import (
    can_create_project,
    clean,
    clean_priority,
    current_user,
    get_in_project,
    get_project,
    redirect,
    render,
    require,
    writable_project,
)

router = APIRouter()


@router.get("/projects")
def project_list(request: Request, archived: bool = False, session: Session = Depends(get_session)):
    user = current_user(request)
    query = (
        select(Project)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user.id)
        .order_by(Project.name)
    )
    if not archived:
        query = query.where(Project.archived.is_(False))
    projects = session.scalars(query).all()
    roles = {
        m.project_id: m.role
        for m in session.scalars(
            select(ProjectMember).where(ProjectMember.user_id == user.id)
        ).all()
    }
    return render(
        request,
        "projects.html",
        session,
        projects=projects,
        show_archived=archived,
        roles=roles,
        can_create_project=can_create_project(session, user),
    )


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
    if not can_create_project(session, current_user(request)):
        raise HTTPException(403)
    return project_form(request, session, None, {})


@router.post("/projects")
def create_project(
    request: Request,
    values: dict = Depends(project_values),
    session: Session = Depends(get_session),
):
    user = current_user(request)
    if not can_create_project(session, user):
        raise HTTPException(403)
    if not values["name"]:
        return project_form(request, session, None, values, error=True)
    project = Project(**values)
    project.members.append(ProjectMember(user_id=user.id, role="manager"))
    session.add(project)
    session.commit()
    return redirect(f"/projects/{project.id}/epics")


@router.get("/projects/{project_id}/edit")
def edit_project(
    request: Request,
    project_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("project.write")),
):
    project = writable_project(session, project_id)
    values = {"name": project.name, "description": project.description}
    return project_form(request, session, project, values)


@router.post("/projects/{project_id}/edit")
def update_project(
    request: Request,
    project_id: int,
    values: dict = Depends(project_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("project.write")),
):
    project = writable_project(session, project_id)
    if not values["name"]:
        return project_form(request, session, project, values, error=True)
    project.name, project.description = values["name"], values["description"]
    session.commit()
    return redirect(f"/projects/{project.id}/epics")


@router.post("/projects/{project_id}/archive")
def archive_project(
    project_id: int,
    confirm: str = Form(...),
    session: Session = Depends(get_session),
    _: None = Depends(require("project.write")),
):
    writable_project(session, project_id).archived = True
    session.commit()
    return redirect("/projects?archived=true")


@router.get("/projects/{project_id}/members")
def member_list(
    request: Request,
    project_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("project.write")),
):
    project = get_project(session, project_id)
    members = session.scalars(
        select(ProjectMember)
        .where(ProjectMember.project_id == project.id)
        .order_by(ProjectMember.role)
    ).all()
    taken = {m.user_id for m in members}
    available = session.scalars(
        select(User).where(User.id.notin_(taken)).order_by(User.full_name)
    ).all()
    return render(
        request,
        "members.html",
        session,
        project,
        members=members,
        available_users=available,
        roles=ROLES,
    )


@router.post("/projects/{project_id}/members")
def add_member(
    project_id: int,
    user_id: int = Form(...),
    role: str = Form(...),
    session: Session = Depends(get_session),
    _: None = Depends(require("project.write")),
):
    project = get_project(session, project_id)
    if role not in ROLES or session.get(User, user_id) is None:
        raise HTTPException(422)
    if session.get(ProjectMember, (project.id, user_id)) is not None:
        raise HTTPException(422)
    session.add(ProjectMember(project_id=project.id, user_id=user_id, role=role))
    session.commit()
    return redirect(f"/projects/{project.id}/members")


@router.post("/projects/{project_id}/members/{user_id}/remove")
def remove_member(
    project_id: int,
    user_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("project.write")),
):
    project = get_project(session, project_id)
    member = session.get(ProjectMember, (project.id, user_id))
    if member is not None:
        session.delete(member)
        session.commit()
    return redirect(f"/projects/{project.id}/members")


def project_epics(session: Session, project_id: int):
    query = select(Epic).where(Epic.project_id == project_id).order_by(Epic.id)
    return session.scalars(query).all()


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
def new_epic(
    request: Request,
    project_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("epic.write")),
):
    project = writable_project(session, project_id)
    return epic_form(request, session, project, None, {"priority": "medium"})


@router.post("/projects/{project_id}/epics")
def create_epic(
    request: Request,
    project_id: int,
    values: dict = Depends(epic_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("epic.write")),
):
    project = writable_project(session, project_id)
    if not values["title"]:
        return epic_form(request, session, project, None, values, error=True)
    session.add(Epic(project_id=project.id, **values))
    session.commit()
    return redirect(f"/projects/{project.id}/epics")


@router.get("/projects/{project_id}/epics/{epic_id}/edit")
def edit_epic(
    request: Request,
    project_id: int,
    epic_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("epic.write")),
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
    _: None = Depends(require("epic.write")),
):
    project = writable_project(session, project_id)
    epic = get_in_project(session, Epic, epic_id, project.id)
    if not values["title"]:
        return epic_form(request, session, project, epic, values, error=True)
    for key, value in values.items():
        setattr(epic, key, value)
    session.commit()
    return redirect(f"/projects/{project.id}/epics")
