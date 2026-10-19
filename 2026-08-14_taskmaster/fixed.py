"""
TaskMaster CLI
--------------
A small JSON-backed task manager, corrected from the AI-generated
``broken.py``. See ``notes.md`` for the full bug log.

Usage:
    python3 fixed.py                    # store tasks in ./tasks.json
    python3 fixed.py --file my.json     # store tasks somewhere else
                                        # (or set TASKMASTER_FILE)
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from typing import Any

# Default file to store tasks (overridable via --file / $TASKMASTER_FILE)
DEFAULT_TASKS_FILE = "tasks.json"

Task = dict[str, Any]


def load_tasks(path: str) -> list[Task]:
    """Load tasks from the JSON file, returning [] if it doesn't exist yet."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        tasks = json.load(f)
    if not isinstance(tasks, list):
        raise ValueError(
            f"{path}: expected a JSON list of tasks, got {type(tasks).__name__}"
        )
    return tasks


def save_tasks(tasks: list[Task], path: str) -> None:
    """Atomically save tasks so an interrupted write can't corrupt the file."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".tasks-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=4, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp_path, path)
    except BaseException:
        os.unlink(tmp_path)
        raise


def next_id(tasks: list[Task]) -> int:
    """Return an ID that is not currently used by any stored task.

    Derived from the highest existing ID, not the list length, so deleting a
    task can never cause a future task to reuse its ID.
    """
    return max((task["id"] for task in tasks), default=0) + 1


def find_task(tasks: list[Task], task_id: int) -> Task | None:
    """Return the task with ``task_id``, or None."""
    return next((task for task in tasks if task["id"] == task_id), None)


def add_task(tasks: list[Task], description: str) -> Task:
    """Add a new task and return it. Does not save; the caller does."""
    description = description.strip()
    if not description:
        raise ValueError("task description must not be empty")

    task = {"id": next_id(tasks), "description": description, "completed": False}
    tasks.append(task)
    return task


def complete_task(tasks: list[Task], task_id: int) -> bool:
    """Mark a task as completed. Returns False if the ID doesn't exist."""
    task = find_task(tasks, task_id)
    if task is None:
        return False
    task["completed"] = True
    return True


def delete_task(tasks: list[Task], task_id: int) -> bool:
    """Delete a task. Returns False if the ID doesn't exist."""
    task = find_task(tasks, task_id)
    if task is None:
        return False
    tasks.remove(task)
    return True


def format_tasks(tasks: list[Task]) -> list[str]:
    """Render tasks as display lines (pure, so it's easy to test)."""
    lines = []
    for task in tasks:
        status = "✓" if task["completed"] else "✗"
        lines.append(f"[{status}] {task['id']}: {task['description']}")
    return lines


def read_int(prompt: str) -> int | None:
    """Prompt until a positive integer is entered.

    Returns None if the user enters an empty line, which cancels the action.
    Rejecting zero/negative IDs up front avoids an "accepted, then reported as
    not found" round trip for input that could never be a valid ID.
    """
    while True:
        raw = input(prompt).strip()
        if not raw:
            return None
        try:
            value = int(raw)
        except ValueError:
            print("Invalid ID. Please enter a number.")
            continue
        if value < 1:
            print("Invalid ID. Task IDs start at 1.")
            continue
        return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TaskMaster CLI")
    parser.add_argument(
        "--file",
        default=os.environ.get("TASKMASTER_FILE", DEFAULT_TASKS_FILE),
        help=f"JSON file used to store tasks (default: {DEFAULT_TASKS_FILE})",
    )
    args = parser.parse_args(argv)

    while True:
        tasks = load_tasks(args.file)

        print("\n--- TaskMaster CLI ---")
        print("1. Add Task")
        print("2. List Tasks")
        print("3. Complete Task")
        print("4. Delete Task")
        print("5. Exit")
        choice = input("Choose an option (1-5): ").strip()

        if choice == "1":
            description = input("Enter task description: ")
            try:
                task = add_task(tasks, description)
            except ValueError as exc:
                print(f"Cannot add task: {exc}")
                continue
            save_tasks(tasks, args.file)
            print(f"Task '{task['description']}' added with ID {task['id']}.")
        elif choice == "2":
            if not tasks:
                print("No tasks found.")
                continue
            for line in format_tasks(tasks):
                print(line)
        elif choice == "3":
            task_id = read_int("Enter task ID to complete: ")
            if task_id is None:
                continue
            if complete_task(tasks, task_id):
                save_tasks(tasks, args.file)
                print(f"Task {task_id} marked as completed.")
            else:
                print(f"Task {task_id} not found.")
        elif choice == "4":
            task_id = read_int("Enter task ID to delete: ")
            if task_id is None:
                continue
            if delete_task(tasks, task_id):
                save_tasks(tasks, args.file)
                print(f"Task {task_id} deleted.")
            else:
                print(f"Task {task_id} not found.")
        elif choice == "5":
            print("Goodbye!")
            return 0
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    raise SystemExit(main())
