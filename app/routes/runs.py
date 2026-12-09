"""Test execution (FR-18, FR-19) and run history (FR-24)."""

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_session
from app.models import StepResult, TestCase, TestRun
from app.status import STEP_RESULTS
from app.web import clean, get_in_project, get_project, redirect, render, require, writable_project

router = APIRouter(prefix="/projects/{project_id}")


def get_run(session: Session, run_id: int, project_id: int) -> TestRun:
    run = session.get(TestRun, run_id)
    if run is None or run.test_case.project_id != project_id:
        raise HTTPException(404)
    return run


@router.post("/tests/{test_id}/runs")
def start_run(
    project_id: int,
    test_id: int,
    tester: str = Form(""),
    session: Session = Depends(get_session),
    _: None = Depends(require("run.write")),
):
    writable_project(session, project_id)
    case = get_in_project(session, TestCase, test_id, project_id)
    tester = clean(tester, 100)
    if not tester or not case.steps:
        raise HTTPException(422)
    run = TestRun(
        tester=tester,
        results=[
            StepResult(position=s.position, action=s.action, expected=s.expected)
            for s in case.steps
        ],
    )
    case.runs.append(run)
    session.commit()
    return redirect(f"/projects/{project_id}/runs/{run.id}")


@router.get("/runs/{run_id}")
def run_detail(
    request: Request, project_id: int, run_id: int, session: Session = Depends(get_session)
):
    project = get_project(session, project_id)
    run = get_run(session, run_id, project.id)
    latest = run.test_case.runs[-1].id == run.id
    return render(
        request,
        "run.html",
        session,
        project,
        run=run,
        editable=latest and not project.archived,
        latest=latest,
        step_results=STEP_RESULTS,
    )


@router.post("/runs/{run_id}/results/{result_id}")
def set_result(
    project_id: int,
    run_id: int,
    result_id: int,
    result: str = Form(...),
    comment: str = Form(""),
    session: Session = Depends(get_session),
    _: None = Depends(require("run.write")),
):
    writable_project(session, project_id)
    run = get_run(session, run_id, project_id)
    if run.test_case.runs[-1].id != run.id:
        raise HTTPException(409)  # older runs are history
    row = next((r for r in run.results if r.id == result_id), None)
    if row is None:
        raise HTTPException(404)
    if result not in STEP_RESULTS:
        raise HTTPException(422)
    row.result, row.comment = result, clean(comment)
    session.commit()
    return redirect(f"/projects/{project_id}/runs/{run_id}")


@router.get("/results")
def history(request: Request, project_id: int, session: Session = Depends(get_session)):
    project = get_project(session, project_id)
    runs = session.scalars(
        select(TestRun)
        .join(TestCase)
        .where(TestCase.project_id == project.id)
        .options(selectinload(TestRun.results), selectinload(TestRun.test_case))
        .order_by(TestRun.id.desc())
    ).all()
    return render(request, "results.html", session, project, runs=runs)
