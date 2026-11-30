"""Tests for TaskStore: ids, filtering, persistence. Covers BUGS #4, #5, #6."""

from __future__ import annotations

import json

import pytest

from task_tracker.models import Task


def test_add_assigns_ids(store, sample):
    ids = [store.add(t).id for t in sample]
    assert ids == [1, 2, 3]


# ---------------------------------------------------------------- BUG #4
def test_ids_unique_after_deletion(store):
    a = store.add(Task(title="a"))
    b = store.add(Task(title="b"))
    store.remove(a.id)

    c = store.add(Task(title="c"))

    existing = [b.id, c.id]
    assert len(set(existing)) == len(existing), "ids must stay unique"
    assert c.id not in (a.id,), "new id must not collide with a deleted id"


def test_load_bumps_counter_so_new_ids_do_not_clash(tmp_path):
    from task_tracker.store import TaskStore

    path = tmp_path / "tasks.json"
    first = TaskStore(path)
    first.add(Task(title="one"))
    first.add(Task(title="two"))
    first.save()

    second = TaskStore(path)
    second.load()
    new = second.add(Task(title="three"))

    assert new.id == 3, "new id must continue after loaded max id"


# ---------------------------------------------------------------- BUG #5
def test_filter_by_tag(store, sample):
    for t in sample:
        store.add(t)

    found = store.filter(tag="work")
    assert [t.title for t in found] == ["Write report"]


def test_filter_by_tag_case_insensitive(store, sample):
    for t in sample:
        store.add(t)

    found = store.filter(tag="FAMILY")
    assert [t.title for t in found] == ["Call mom"]


def test_filter_combines(store, sample):
    for t in sample:
        store.add(t)

    found = store.filter(priority="low", done=False, tag="home")
    assert [t.title for t in found] == ["Buy milk"]


def test_filter_no_args_returns_all(store, sample):
    for t in sample:
        store.add(t)
    assert len(store.filter()) == 3


# ---------------------------------------------------------------- BUG #6
def test_save_creates_missing_parent_directories(tmp_path):
    from task_tracker.store import TaskStore

    deep = tmp_path / "data" / "nested" / "tasks.json"
    s = TaskStore(deep)
    s.add(Task(title="persisted"))
    s.save()

    assert deep.exists(), "save() must create missing parent directories"

    # And it must be valid JSON we can read back.
    raw = json.loads(deep.read_text(encoding="utf-8"))
    assert raw[0]["title"] == "persisted"


def test_remove_missing_raises(store):
    with pytest.raises(KeyError):
        store.remove(999)


def test_complete_marks_done(store):
    t = store.add(Task(title="x"))
    store.complete(t.id)
    assert store.get(t.id).done is True
