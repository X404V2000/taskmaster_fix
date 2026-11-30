"""A small command-line task tracker.

Run it from the project root (after activating the venv):

    python -m task_tracker --help
    python -m task_tracker --file data/tasks.json add "Buy milk" --priority high
    python -m task_tracker --file data/tasks.json list

WEEK 1 NOTE: This file has a runtime crash in `main()`. See BUG #7.
"""

from __future__ import annotations

import argparse
import sys

from .models import Task
from .store import TaskStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="task_tracker", description="Tiny task tracker")
    parser.add_argument(
        "--file",
        default="data/tasks.json",
        help="path to the JSON store (default: data/tasks.json)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="add a task")
    add.add_argument("title", help="task title")
    add.add_argument("--priority", default="medium", choices=["low", "medium", "high"])
    add.add_argument("--tag", action="append", default=[], dest="tags", help="repeatable tag")

    ls = sub.add_parser("list", help="list tasks")
    ls.add_argument("--done", action="store_true", help="show only completed")
    ls.add_argument("--todo", action="store_true", help="show only incomplete")
    ls.add_argument("--priority", choices=["low", "medium", "high"], default=None)
    ls.add_argument("--tag", default=None)

    done = sub.add_parser("done", help="mark a task complete")
    done.add_argument("id", type=int)

    rm = sub.add_parser("rm", help="delete a task")
    rm.add_argument("id", type=int)

    return parser


def format_task(task: Task) -> str:
    """One-line representation of a task for the terminal."""
    box = "[x]" if task.done else "[ ]"
    tags = f"  #{' #'.join(task.tags)}" if task.tags else ""
    return f"{task.id:>3} {box} {task.title} ({task.priority}){tags}"


def cmd_add(store: TaskStore, args: argparse.Namespace) -> int:
    task = Task(title=args.title, priority=args.priority, tags=list(args.tags))
    try:
        store.add(task)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    store.save()
    print(f"added task {task.id}: {task.title}")
    return 0


def cmd_list(store: TaskStore, args: argparse.Namespace) -> int:
    done_filter = None
    if args.done:
        done_filter = True
    elif args.todo:
        done_filter = False

    tasks = store.filter(priority=args.priority, done=done_filter, tag=args.tag)
    if not tasks:
        print("(no tasks)")
        return 0
    for task in tasks:
        print(format_task(task))
    return 0


def cmd_done(store: TaskStore, args: argparse.Namespace) -> int:
    try:
        task = store.complete(args.id)
    except KeyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    store.save()
    print(f"completed task {task.id}: {task.title}")
    return 0


def cmd_rm(store: TaskStore, args: argparse.Namespace) -> int:
    try:
        store.remove(args.id)
    except KeyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    store.save()
    print(f"removed task {args.id}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    store = TaskStore(args.file)
    store.load()

    # BUG #7: the dispatch table maps "complete" but the subparser is "done".
    # Running `done 1` raises a KeyError. Fix the mapping.
    commands = {
        "add": cmd_add,
        "list": cmd_list,
        "complete": cmd_done,
        "rm": cmd_rm,
    }
    handler = commands[args.command]
    return handler(store, args)


if __name__ == "__main__":
    raise SystemExit(main())
