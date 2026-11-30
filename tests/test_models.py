"""Tests for Task model: validation + serialization. Covers BUGS #1, #2, #3."""

from __future__ import annotations

from datetime import date

from task_tracker.models import Task


# ---------------------------------------------------------------- BUG #1
def test_priority_valid_lowercase():
    assert Task(title="t", priority="high").validate() == []


def test_priority_is_case_insensitive():
    # "High", "HIGH", " high " should all be accepted.
    assert Task(title="t", priority="High").validate() == []
    assert Task(title="t", priority="HIGH").validate() == []
    assert Task(title="t", priority=" high ").validate() == []


def test_priority_invalid_still_rejected():
    problems = Task(title="t", priority="urgent").validate()
    assert problems, "bogus priority should produce a problem"


def test_empty_title_rejected():
    assert Task(title="   ").validate() != []


# ---------------------------------------------------------------- BUG #2
def test_to_dict_includes_id():
    task = Task(title="t")
    task.id = 42
    data = task.to_dict()
    assert data["id"] == 42, "to_dict() must include the task id"


# ---------------------------------------------------------------- BUG #3
def test_created_on_roundtrip_is_date_object():
    task = Task(title="t", created_on=date(2024, 5, 17))
    task.id = 1
    restored = Task.from_dict(task.to_dict())
    assert isinstance(restored.created_on, date)
    assert restored.created_on == date(2024, 5, 17)


def test_roundtrip_preserves_everything():
    task = Task(title="Write report", priority="high", tags=["a", "b"])
    task.id = 7

    restored = Task.from_dict(task.to_dict())

    assert restored == task
