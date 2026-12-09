"""Shared request helpers: templates, language, lookups, form cleaning, auth and roles."""

from pathlib import Path

from fastapi import Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import permissions
from app.db import get_session
from app.derive import case_status, run_status, status_of
from app.i18n import DEFAULT_LANG, STRINGS, translator
from app.models import PRIORITIES, Project, ProjectMember, User

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
templates.env.globals.update(case_status=case_status, run_status=run_status, status_of=status_of)


def language(request: Request) -> str:
    lang = request.query_params.get("lang") or request.cookies.get("lang")
    return lang if lang in STRINGS else DEFAULT_LANG


def current_user(request: Request) -> User | None:
    """Set by the auth middleware in app/main.py on every request."""
    return getattr(request.state, "user", None)


def member_role(session: Session, project_id: int, user: User | None) -> str | None:
    if user is None:
        return None
    member = session.get(ProjectMember, (project_id, user.id))
    return member.role if member else None


def can_create_project(session: Session, user: User | None) -> bool:
    if user is None:
        return False
    return (
        session.scalar(
            select(ProjectMember).where(
                ProjectMember.user_id == user.id, ProjectMember.role == "manager"
            )
        )
        is not None
    )


def require(action: str):
    """A dependency factory: Depends(require("epic.write")) 403s unless the caller's
    role in this project (from the project_id path param) allows the action."""

    def check(request: Request, project_id: int, session: Session = Depends(get_session)) -> None:
        role = member_role(session, project_id, current_user(request))
        if not permissions.allowed(role, action):
            raise HTTPException(403)

    return check


def safe_next(path: str | None, default: str = "/dashboard") -> str:
    """Only ever redirect to a relative path on this site (no open redirect)."""
    if not path or not path.startswith("/") or path.startswith("//") or "://" in path:
        return default
    return path


def render(
    request: Request,
    name: str,
    session: Session | None = None,
    project: Project | None = None,
    status_code: int = 200,
    **context,
):
    lang = language(request)
    user = current_user(request)
    selectable = []
    if session is not None and user is not None:
        selectable = session.scalars(
            select(Project)
            .join(ProjectMember, ProjectMember.project_id == Project.id)
            .where(ProjectMember.user_id == user.id, Project.archived.is_(False))
            .order_by(Project.name)
        ).all()
    role = member_role(session, project.id, user) if session is not None and project else None
    context.update(
        t=translator(lang),
        lang=lang,
        user=user,
        member_role=role,
        can=lambda action: permissions.allowed(role, action),
        project=project,
        all_projects=selectable,
        priorities=PRIORITIES,
    )
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)


def get_project(session: Session, project_id: int) -> Project:
    project = session.get(Project, project_id)
    if project is None:
        raise HTTPException(404)
    return project


def writable_project(session: Session, project_id: int) -> Project:
    """Every write goes through here: archived projects are read-only (FR-03)."""
    project = get_project(session, project_id)
    if project.archived:
        raise HTTPException(409)
    return project


def get_in_project(session: Session, model, item_id: int, project_id: int):
    """Load a row that carries project_id, or 404 if it is not in this project."""
    item = session.get(model, item_id)
    if item is None or item.project_id != project_id:
        raise HTTPException(404)
    return item


def clean(value: str, limit: int = 5000) -> str:
    return value.replace("\r\n", "\n").strip()[:limit]


def clean_priority(value: str) -> str:
    if value not in PRIORITIES:
        raise HTTPException(422)
    return value
