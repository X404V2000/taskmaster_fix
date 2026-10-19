"""Regression tests for 2026-08-14_taskmaster/fixed.py.

Each test maps back to a bug in that week's notes.md.
"""

from __future__ import annotations

import json

import pytest


# --- Bug 1 & 2: dicts must be accessed with keys, not attributes -------------


def test_complete_task_sets_completed_key(tasks_module):
    tasks = [{"id": 1, "description": "milk", "completed": False}]
    assert tasks_module.complete_task(tasks, 1) is True
    assert tasks[0]["completed"] is True


def test_format_tasks_renders_status(tasks_module):
    tasks = [
        {"id": 1, "description": "milk", "completed": True},
        {"id": 2, "description": "eggs", "completed": False},
    ]
    assert tasks_module.format_tasks(tasks) == ["[✓] 1: milk", "[✗] 2: eggs"]


# --- Unknown IDs are reported, never crash ----------------------------------


def test_complete_and_delete_missing_id_return_false(tasks_module):
    tasks = [{"id": 1, "description": "milk", "completed": False}]
    assert tasks_module.complete_task(tasks, 99) is False
    assert tasks_module.delete_task(tasks, 99) is False
    assert len(tasks) == 1


# --- Bug 6: ID collision after deletion ------------------------------------


def test_ids_are_not_reused_after_delete(tasks_module):
    tasks = []
    for description in ("one", "two", "three"):
        tasks_module.add_task(tasks, description)

    assert tasks_module.delete_task(tasks, 2) is True
    new_task = tasks_module.add_task(tasks, "four")

    assert new_task["id"] == 4
    ids = [task["id"] for task in tasks]
    assert len(ids) == len(set(ids)), f"duplicate IDs: {ids}"


def test_next_id_from_empty_list_is_one(tasks_module):
    assert tasks_module.next_id([]) == 1


def test_next_id_handles_unsorted_tasks(tasks_module):
    tasks = [
        {"id": 7, "description": "a", "completed": False},
        {"id": 3, "description": "b", "completed": False},
    ]
    assert tasks_module.next_id(tasks) == 8


# --- Bug 5 / empty input ----------------------------------------------------


def test_add_task_strips_whitespace(tasks_module):
    task = tasks_module.add_task([], "  buy milk  ")
    assert task["description"] == "buy milk"


def test_add_task_rejects_blank_description(tasks_module):
    tasks = []
    with pytest.raises(ValueError):
        tasks_module.add_task(tasks, "   ")
    assert tasks == []


# --- Bug 3 / 4: input handling ----------------------------------------------


def test_read_int_reprompts_until_valid(tasks_module, monkeypatch, capsys):
    answers = iter(["abc", "0", "-2", "3"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))

    assert tasks_module.read_int("ID: ") == 3
    assert "Invalid ID" in capsys.readouterr().out


def test_read_int_empty_input_cancels(tasks_module, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _prompt: "   ")
    assert tasks_module.read_int("ID: ") is None


# --- Persistence ------------------------------------------------------------


def test_save_and_load_round_trip(tasks_module, tmp_path):
    path = tmp_path / "tasks.json"
    tasks = [{"id": 1, "description": "mil: k", "completed": False}]
    tasks_module.save_tasks(tasks, str(path))

    assert tasks_module.load_tasks(str(path)) == tasks
    # ensure_ascii=False keeps non-ASCII text readable in the file
    assert "mil: k" in path.read_text(encoding="utf-8")


def test_load_tasks_missing_file_returns_empty_list(tasks_module, tmp_path):
    assert tasks_module.load_tasks(str(tmp_path / "nope.json")) == []


def test_load_tasks_rejects_non_list_json(tasks_module, tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text(json.dumps({"id": 1}), encoding="utf-8")
    with pytest.raises(ValueError):
        tasks_module.load_tasks(str(path))


def test_save_tasks_leaves_no_temp_files(tasks_module, tmp_path):
    path = tmp_path / "tasks.json"
    tasks_module.save_tasks([], str(path))
    assert [p.name for p in tmp_path.iterdir()] == ["tasks.json"]


# --- End-to-end: the delete-then-add flow from the notes ---------------------


def test_cli_delete_then_add_does_not_collide(tasks_module, tmp_path):
    path = str(tmp_path / "tasks.json")
    scripted = iter(
        [
            "1", "buy milk",
            "1", "deploy api",
            "1", "write blog",
            "4", "2",                    # delete the middle task
            "1", "new task",
            "2",                         # list
            "5",
        ]
    )
    answers = iter(scripted)

    def fake_input(prompt=""):
        try:
            return next(answers)
        except StopIteration:
            raise AssertionError(f"unexpected extra prompt: {prompt!r}") from None

    import builtins

    original_input = builtins.input
    builtins.input = fake_input
    try:
        assert tasks_module.main(["--file", path]) == 0
    finally:
        builtins.input = original_input

    stored = tasks_module.load_tasks(path)
    assert [task["id"] for task in stored] == [1, 3, 4]
    assert stored[-1]["description"] == "new task"
