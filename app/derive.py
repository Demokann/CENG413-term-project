"""Applies the pure status rules to loaded rows. The latest run counts (FR-24)."""

from sqlalchemy.orm import selectinload

from app.models import Requirement, TestCase, TestRun
from app.status import requirement_status, test_status

# Loader options so status can be computed without one query per row.
CASE_RUNS = selectinload(TestCase.runs).selectinload(TestRun.results)
REQUIREMENT_RUNS = (
    selectinload(Requirement.test_cases).selectinload(TestCase.runs).selectinload(TestRun.results)
)


def run_status(run: TestRun) -> str:
    return test_status([r.result for r in run.results])


def case_status(case: TestCase) -> str:
    return run_status(case.runs[-1]) if case.runs else test_status([])


def status_of(requirement: Requirement) -> str:
    return requirement_status([case_status(c) for c in requirement.test_cases])
