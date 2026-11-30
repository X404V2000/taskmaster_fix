"""Data model for a single task.

WEEK 1 NOTE: This file is INTENTIONALLY BUGGY. Read CHALLENGES.md.
Do not "fix" tests. Fix the source.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


def _parse_date(value):
    if value is None:
        return date.today()
    if isinstance(value, date):
        return value
    return datetime.strptime(value, "%Y-%m-%d").date()


# The set of priority values the app considers valid.
# BUG #1 lives near here (see to_dict / from_dict and validate).
VALID_PRIORITIES = ("low", "medium", "high")


@dataclass
class Task:
    """A single task in the tracker.

    Fields
    ------
    id          : unique, stable integer identifier (assigned by the store)
    title       : short human-readable name (required, non-empty)
    priority    : one of VALID_PRIORITIES
    done        : whether the task is completed
    created_on  : date the task was created (YYYY-MM-DD when serialized)
    tags        : free-form list of short labels
    """

    title: str
    priority: str = "medium"
    done: bool = False
    created_on: date = field(default_factory=date.today)
    tags: list[str] = field(default_factory=list)
    # NOTE: `id` is deliberately NOT a constructor arg; the store assigns it.
    id: int | None = None

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------
    def to_dict(self) -> dict:
        """Return a JSON-serializable dict.

        BUG #2: `id` is missing from the output. After fixing, round-tripping
        a task through to_dict() -> from_dict() must preserve the id.
        """
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "done": self.done,
            "created_on": self.created_on.isoformat(),
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Rebuild a Task from a dict produced by to_dict()."""
        task = cls(
            title=data["title"],
            priority=data.get("priority", "medium"),
            done=data.get("done", False),
            # BUG #3: created_on is stored as an ISO string but never parsed
            # back into a `date`. This makes comparisons/`isinstance` checks fail.
            created_on=_parse_date(data.get("created_on")),
            tags=list(data.get("tags", [])),
        )
        task.id = data.get("id")
        return task

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def validate(self) -> list[str]:
        """Return a list of human-readable problems (empty list == valid).

        BUG #1: priority is compared case-sensitively, so "High" or "HIGH"
        are wrongly rejected. Matching should be case-insensitive.
        """
        problems: list[str] = []
        if not self.title or not self.title.strip():
            problems.append("title must not be empty")
        if self.priority.strip().lower() not in VALID_PRIORITIES:
            problems.append(
                f"priority {self.priority!r} is invalid; "
                f"choose from {VALID_PRIORITIES}"
            )
        return problems
