"""Test cases (FR-09..11, FR-13) and their ordered steps (FR-12)."""

from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.i18n import translator
from app.models import Epic, Requirement, TestCase, TestStep
from app.web import (
    clean,
    get_in_project,
    get_project,
    language,
    redirect,
    render,
    require,
    writable_project,
)

router = APIRouter(prefix="/projects/{project_id}/tests")


def project_requirements(session: Session, project_id: int):
    query = (
        select(Requirement)
        .join(Requirement.epic)
        .where(Epic.project_id == project_id)
        .order_by(Requirement.id)
    )
    return session.scalars(query).all()


def linked_requirements(session: Session, project_id: int, ids: list[int]):
    """FR-11: only requirements of the same project can be linked."""
    wanted = set(ids)
    chosen = [r for r in project_requirements(session, project_id) if r.id in wanted]
    if len(chosen) != len(wanted):
        raise HTTPException(422)
    return chosen


@router.get("")
def test_list(request: Request, project_id: int, session: Session = Depends(get_session)):
    project = get_project(session, project_id)
    query = select(TestCase).where(TestCase.project_id == project.id).order_by(TestCase.id)
    return render(request, "tests.html", session, project, test_cases=session.scalars(query).all())


def test_form(request, session, project, test_case, values, error=False):
    return render(
        request,
        "test_form.html",
        session,
        project,
        422 if error else 200,
        test_case=test_case,
        requirements=project_requirements(session, project.id),
        values=values,
        error=error,
    )


def form_values(
    title: str = Form(""),
    description: str = Form(""),
    requirement_ids: list[int] = Form([]),
) -> dict:
    return {
        "title": clean(title, 200),
        "description": clean(description),
        "requirement_ids": requirement_ids,
    }


def save(session: Session, test_case: TestCase, values: dict) -> None:
    test_case.title = values["title"]
    test_case.description = values["description"]
    test_case.requirements = linked_requirements(
        session, test_case.project_id, values["requirement_ids"]
    )
    session.add(test_case)
    session.commit()


@router.get("/new")
def new_test(
    request: Request,
    project_id: int,
    requirement: int = 0,
    session: Session = Depends(get_session),
    _: None = Depends(require("test.write")),
):
    project = writable_project(session, project_id)
    return test_form(request, session, project, None, {"requirement_ids": [requirement]})


@router.post("")
def create_test(
    request: Request,
    project_id: int,
    values: dict = Depends(form_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("test.write")),
):
    project = writable_project(session, project_id)
    if not values["title"]:
        return test_form(request, session, project, None, values, error=True)
    test_case = TestCase(project_id=project.id)
    save(session, test_case, values)
    return redirect(f"/projects/{project.id}/tests/{test_case.id}")


@router.get("/{test_id}")
def test_detail(
    request: Request, project_id: int, test_id: int, session: Session = Depends(get_session)
):
    project = get_project(session, project_id)
    test_case = get_in_project(session, TestCase, test_id, project.id)
    return render(request, "test.html", session, project, test_case=test_case)


@router.get("/{test_id}/edit")
def edit_test(
    request: Request,
    project_id: int,
    test_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("test.write")),
):
    project = writable_project(session, project_id)
    test_case = get_in_project(session, TestCase, test_id, project.id)
    values = {
        "title": test_case.title,
        "description": test_case.description,
        "requirement_ids": [r.id for r in test_case.requirements],
    }
    return test_form(request, session, project, test_case, values)


@router.post("/{test_id}/edit")
def update_test(
    request: Request,
    project_id: int,
    test_id: int,
    values: dict = Depends(form_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("test.write")),
):
    project = writable_project(session, project_id)
    test_case = get_in_project(session, TestCase, test_id, project.id)
    if not values["title"]:
        return test_form(request, session, project, test_case, values, error=True)
    save(session, test_case, values)
    return redirect(f"/projects/{project.id}/tests/{test_case.id}")


@router.post("/{test_id}/delete")
def delete_test(
    project_id: int,
    test_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("test.write")),
):
    project = writable_project(session, project_id)
    test_case = get_in_project(session, TestCase, test_id, project.id)
    session.delete(test_case)
    session.commit()
    return redirect(f"/projects/{project.id}/tests")


@router.post("/{test_id}/copy")
def copy_test(
    request: Request,
    project_id: int,
    test_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("test.write")),
):
    project = writable_project(session, project_id)
    source = get_in_project(session, TestCase, test_id, project.id)
    suffix = translator(language(request))("test.copy_suffix")
    copy = TestCase(
        project_id=project.id,
        title=f"{source.title[: 199 - len(suffix)]} {suffix}",
        description=source.description,
        requirements=list(source.requirements),
        steps=[
            TestStep(position=s.position, action=s.action, expected=s.expected)
            for s in source.steps
        ],
    )
    session.add(copy)
    session.commit()
    return redirect(f"/projects/{project.id}/tests/{copy.id}")


# --- Steps. htmx requests get the step list back; plain forms get a redirect. ---


def writable_case(session: Session, project_id: int, test_id: int) -> TestCase:
    writable_project(session, project_id)
    return get_in_project(session, TestCase, test_id, project_id)


def find_step(test_case: TestCase, step_id: int) -> TestStep:
    for step in test_case.steps:
        if step.id == step_id:
            return step
    raise HTTPException(404)


def steps_response(request: Request, session: Session, test_case: TestCase, edit_id: int = 0):
    project = get_project(session, test_case.project_id)
    if request.headers.get("hx-request"):
        template = "_steps.html"
    elif edit_id:
        template = "test.html"
    else:
        return redirect(f"/projects/{project.id}/tests/{test_case.id}")
    return render(request, template, session, project, test_case=test_case, edit_id=edit_id)


def renumber(steps: list[TestStep]) -> None:
    for position, step in enumerate(steps, start=1):
        step.position = position


def step_values(action: str = Form(""), expected: str = Form("")) -> dict:
    values = {"action": clean(action), "expected": clean(expected)}
    if not all(values.values()):
        raise HTTPException(422)
    return values


@router.get("/{test_id}/steps")
def show_steps(
    request: Request,
    project_id: int,
    test_id: int,
    edit: int = 0,
    session: Session = Depends(get_session),
):
    get_project(session, project_id)
    test_case = get_in_project(session, TestCase, test_id, project_id)
    return steps_response(request, session, test_case, edit_id=edit)


@router.post("/{test_id}/steps")
def add_step(
    request: Request,
    project_id: int,
    test_id: int,
    values: dict = Depends(step_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("step.write")),
):
    test_case = writable_case(session, project_id, test_id)
    test_case.steps.append(TestStep(position=len(test_case.steps) + 1, **values))
    session.commit()
    return steps_response(request, session, test_case)


@router.post("/{test_id}/steps/{step_id}")
def update_step(
    request: Request,
    project_id: int,
    test_id: int,
    step_id: int,
    values: dict = Depends(step_values),
    session: Session = Depends(get_session),
    _: None = Depends(require("step.write")),
):
    test_case = writable_case(session, project_id, test_id)
    step = find_step(test_case, step_id)
    step.action, step.expected = values["action"], values["expected"]
    session.commit()
    return steps_response(request, session, test_case)


@router.post("/{test_id}/steps/{step_id}/delete")
def delete_step(
    request: Request,
    project_id: int,
    test_id: int,
    step_id: int,
    session: Session = Depends(get_session),
    _: None = Depends(require("step.write")),
):
    test_case = writable_case(session, project_id, test_id)
    test_case.steps.remove(find_step(test_case, step_id))
    renumber(test_case.steps)
    session.commit()
    return steps_response(request, session, test_case)


@router.post("/{test_id}/steps/{step_id}/move")
def move_step(
    request: Request,
    project_id: int,
    test_id: int,
    step_id: int,
    direction: Literal["up", "down"] = Form(...),
    session: Session = Depends(get_session),
    _: None = Depends(require("step.write")),
):
    test_case = writable_case(session, project_id, test_id)
    ordered = list(test_case.steps)
    index = ordered.index(find_step(test_case, step_id))
    target = index - 1 if direction == "up" else index + 1
    if 0 <= target < len(ordered):
        ordered[index], ordered[target] = ordered[target], ordered[index]
        renumber(ordered)
        session.commit()
    return steps_response(request, session, test_case)
