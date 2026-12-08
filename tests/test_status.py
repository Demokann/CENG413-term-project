import pytest

from app import status

P, F, B, N = "passed", "failed", "blocked", "not_run"


@pytest.mark.parametrize(
    "steps, expected",
    [
        ([], N),  # never run, or a case without steps
        ([P], P),
        ([P, P, P], P),
        ([F], F),
        ([P, F, P], F),
        ([F, B], F),
        ([F, N], F),
        ([N], N),
        ([B], N),
        ([P, N], N),
        ([P, B], N),
    ],
)
def test_test_status(steps, expected):
    assert status.test_status(steps) == expected


@pytest.mark.parametrize(
    "tests, expected",
    [
        ([], "waiting"),  # no tests
        ([P], "verified"),
        ([P, P], "verified"),
        ([F], "failed"),
        ([P, F], "failed"),
        ([N, F], "failed"),  # failed always wins
        ([N], "waiting"),
        ([P, N], "waiting"),
    ],
)
def test_requirement_status(tests, expected):
    assert status.requirement_status(tests) == expected


def test_latest_run_counts_after_a_failure():
    runs = [[F, P], [N, N], [P, P]]  # failed, re-run started, re-run passed
    latest = [status.test_status(run) for run in runs]
    assert latest == [F, N, P]
    assert [status.requirement_status([s]) for s in latest] == ["failed", "waiting", "verified"]
