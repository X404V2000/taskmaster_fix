"""In-memory + JSON-on-disk storage for tasks.

WEEK 1 NOTE: This file is INTENTIONALLY BUGGY. Read CHALLENGES.md.
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import Task


class TaskStore:
    """Holds tasks in memory and can save/load them from a JSON file.

    BUG #4: adding a task re-uses `len(tasks) + 1` for ids. Delete a task,
    then add a new one, and ids collide. Use a monotonic counter instead, and
    make sure loaded ids bump the counter so new ids never clash with old ones.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.tasks: list[Task] = []
        self._next_id = 1

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def add(self, task: Task) -> Task:
        """Assign an id, validate, store, and return the task."""
        problems = task.validate()
        if problems:
            raise ValueError("; ".join(problems))

        task.id = self._next_id
        self._next_id += 1
        self.tasks.append(task)
        return task

    def get(self, task_id: int) -> Task:
        """Return the task with `task_id`, or raise KeyError."""
        for task in self.tasks:
            if task.id == task_id:
                return task
        raise KeyError(f"no task with id {task_id}")

    def remove(self, task_id: int) -> None:
        """Delete a task by id. Raise KeyError if it does not exist."""
        self.tasks.remove(self.get(task_id))

    def complete(self, task_id: int) -> Task:
        """Mark a task done and return it."""
        task = self.get(task_id)
        task.done = True
        return task

    def filter(
        self,
        *,
        priority: str | None = None,
        done: bool | None = None,
        tag: str | None = None,
    ) -> list[Task]:
        """Return tasks matching ALL provided filters (each optional).

        BUG #5: `tag` filtering is not implemented -- passing tag=... is
        silently ignored. It should do a case-insensitive membership check.
        """
        result = []
        for task in self.tasks:
            if priority is not None and task.priority != priority:
                continue
            if done is not None and task.done != done:
                continue
            if tag is not None:
                wanted = tag.strip().lower()
                if wanted not in (t.strip().lower() for t in task.tags):
                    continue
            result.append(task)
        return result

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self) -> None:
        """Write all tasks to disk as JSON.

        BUG #6: the parent directory is assumed to exist. Saving to
        "data/nested/tasks.json" fails if `data/nested` was never created.
        """
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [task.to_dict() for task in self.tasks]
        with self.path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)

    def load(self) -> None:
        """Load tasks from disk. A missing file is treated as empty."""
        if not self.path.exists():
            self.tasks = []
            return
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        self.tasks = [Task.from_dict(item) for item in raw]
        max_id = max((t.id for t in self.tasks if t.id is not None), default=0)
        self._next_id = max(self._next_id, max_id + 1)
