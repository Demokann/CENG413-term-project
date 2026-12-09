"""The permission matrix: one place, action -> allowed roles. See app/web.py's `require`."""

ACTIONS: dict[str, tuple[str, ...]] = {
    "project.write": ("manager",),  # edit, archive, members
    "epic.write": ("manager",),
    "sprint.write": ("manager",),  # create, state change, add/remove requirement
    "requirement.write": ("business_analyst",),
    "test.write": ("qa_analyst",),  # create, edit, copy, delete, link to requirements
    "step.write": ("qa_analyst",),
    "run.write": ("qa_analyst",),  # start a run, set a step result
}


def allowed(role: str | None, action: str) -> bool:
    return role in ACTIONS[action]
