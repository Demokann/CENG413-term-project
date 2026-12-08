"""Shared request helpers: templates, language, lookups, form cleaning."""

from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.derive import case_status, run_status, status_of
from app.i18n import DEFAULT_LANG, STRINGS, translator
from app.models import PRIORITIES, Project

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
templates.env.globals.update(case_status=case_status, run_status=run_status, status_of=status_of)


def language(request: Request) -> str:
    lang = request.query_params.get("lang") or request.cookies.get("lang")
    return lang if lang in STRINGS else DEFAULT_LANG


def render(
    request: Request,
    name: str,
    session: Session | None = None,
    project: Project | None = None,
    status_code: int = 200,
    **context,
):
    lang = language(request)
    selectable = []
    if session is not None:
        selectable = session.scalars(
            select(Project).where(Project.archived.is_(False)).order_by(Project.name)
        ).all()
    context.update(
        t=translator(lang),
        lang=lang,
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
