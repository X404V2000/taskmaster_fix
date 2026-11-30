"""Shared fixtures for the grader tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Make `src/` importable so tests run without installing the package.
SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from task_tracker.models import Task  # noqa: E402
from task_tracker.store import TaskStore  # noqa: E402


@pytest.fixture
def store(tmp_path: Path) -> TaskStore:
    """A fresh, empty store backed by a temp file."""
    return TaskStore(tmp_path / "tasks.json")


@pytest.fixture
def sample() -> list[Task]:
    return [
        Task(title="Write report", priority="high", tags=["work"]),
        Task(title="Buy milk", priority="low", tags=["home", "errand"]),
        Task(title="Call mom", priority="medium", tags=["Family"]),
    ]
