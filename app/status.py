"""Derived status rules (FR-20, FR-21). Pure functions: no database access."""

from collections.abc import Sequence

STEP_RESULTS = ("passed", "failed", "blocked", "not_run")
REQUIREMENT_STATUSES = ("waiting", "failed", "verified")


def test_status(step_results: Sequence[str]) -> str:
    """Status of a test from the step results of its latest run (empty when never run)."""
    if "failed" in step_results:
        return "failed"
    if step_results and all(result == "passed" for result in step_results):
        return "passed"
    return "not_run"


def requirement_status(test_statuses: Sequence[str]) -> str:
    """Status of a requirement from the statuses of its linked tests."""
    if "failed" in test_statuses:
        return "failed"
    if test_statuses and all(status == "passed" for status in test_statuses):
        return "verified"
    return "waiting"
