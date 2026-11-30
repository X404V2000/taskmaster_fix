# Week 1 — Challenges (read WALKTHROUGH.md first)

Each challenge follows the same shape:

- **Run this** — a command to reproduce it
- **What you see** — the symptom
- **What should happen** — the contract the tests enforce
- **Hints** — try without them first; they're collapsed below the symptom on
  purpose. Don't scroll to the bottom.

Work top to bottom. Later bugs depend on earlier fixes (especially #2/#3 → #7).

---

## Bug #1 — Priorities are rejected unless lowercase

**File:** `src/task_tracker/models.py` → `Task.validate`

**Run this**
```bash
python -m pytest tests/test_models.py::test_priority_is_case_insensitive -vv
```

**What you see**
```
assert ["priority 'High' is invalid; choose from ('low', 'medium', 'high')"] == []
```

**What should happen**
`"High"`, `"HIGH"`, `" high "` should all validate as `high`.
`"urgent"` must still be rejected.

**Hints**
- You're comparing the raw string against lowercase values.
- Normalise first: strip whitespace, then lowercase. Compare against a
  normalized copy of `VALID_PRIORITIES`.
- Follow-up thought (no code needed yet): should `store.add()` also normalise
  the stored priority? Note it in SUBMISSION.md.

---

## Bug #2 — `to_dict()` forgets the `id`

**File:** `src/task_tracker/models.py` → `Task.to_dict`

**Run this**
```bash
python -m pytest tests/test_models.py::test_to_dict_includes_id -vv
```

**What you see**
```
KeyError: 'id'
```

**What should happen**
The dict returned by `to_dict()` must contain `"id"`. Without it, saving to disk
loses the id, and after reload every task's id is `None`.

**Hints**
- Look at the dict literal inside `to_dict()`. One field is missing.
- It's a one-line addition. Order in a dict literal doesn't matter for JSON.

---

## Bug #3 — `created_on` comes back as a string

**File:** `src/task_tracker/models.py` → `Task.from_dict`

**Run this**
```bash
python -m pytest tests/test_models.py::test_created_on_roundtrip_is_date_object -vv
```

**What you see**
```
assert isinstance(restored.created_on, date)   # it's a str
```

**What should happen**
`to_dict()` writes `created_on` as `"2024-05-17"`. `from_dict()` must turn that
string back into a `datetime.date`.

**Hints**
- `date.today()` is the *default* — it's not parsing anything.
- Use `datetime.strptime(value, "%Y-%m-%d").date()`.
- Be defensive: if the value is already a `date`, return it; if it's `None`, fall
  back to `date.today()`.
- `datetime` is already imported at the top of the file.

---

## Bug #4 — Two tasks end up with the same id

**File:** `src/task_tracker/store.py` → `TaskStore.add` (and `load`)

**Run this**
```bash
python -m pytest tests/test_store.py::test_ids_unique_after_deletion -vv
```

**What you see**
```
a = add("a")   # id 1
b = add("b")   # id 2
remove(a)      # list now has 1 task
c = add("c")   # id = len(tasks)+1 = 2  -> collides with b!
```

**What should happen**
Ids are unique and monotonic. After deleting, the next id must not be reused.
Also, after `load()`-ing a saved file, the next new id must continue from the
highest loaded id (see `test_load_bumps_counter_so_new_ids_do_not_clash`).

**Hints**
- Stop deriving the id from `len(self.tasks)`. Keep a counter on the store.
- In `__init__` add `self._next_id = 1`. In `add()`, use it and increment it.
- In `load()`, after rebuilding `self.tasks`, bump the counter to
  `max(id) + 1` so a reload can't re-issue old ids.

---

## Bug #5 — `filter(tag=...)` silently does nothing

**File:** `src/task_tracker/store.py` → `TaskStore.filter`

**Run this**
```bash
python -m pytest tests/test_store.py::test_filter_by_tag -vv
python -m pytest tests/test_store.py::test_filter_by_tag_case_insensitive -vv
```

**What you see**
All tasks are returned even though you filtered by a tag.

**What should happen**
- Tag match is **case-insensitive** (`tag="FAMILY"` finds `["Family"]`).
- Filters **combine** with AND (`priority=`, `done=`, `tag=` must all hold).
- Still works when only some filters are given.

**Hints**
- There's a `# TODO (bug #5)` marker in the loop. That's where the check goes.
- Build a normalized set of the task's tags and test membership:
  `if tag.strip().lower() not in {t.lower() for t in task.tags}: continue`.
- `continue` already means "skip this task", matching the other filters.

---

## Bug #6 — `save()` crashes when the folder doesn't exist

**File:** `src/task_tracker/store.py` → `TaskStore.save`

**Run this**
```bash
python -m pytest tests/test_store.py::test_save_creates_missing_parent_directories -vv
```

**What you see**
```
FileNotFoundError: ... /data/nested/tasks.json
```

**What should happen**
`save()` creates any missing parent directories, then writes valid JSON.

**Hints**
- `self.path` is a `Path`. You can ask it for its parent.
- `self.path.parent.mkdir(parents=True, exist_ok=True)` — `parents=True` makes
  nested folders, `exist_ok=True` avoids an error if it already exists.
- Put it before `open(...)`.

---

## Bug #7 — `done` command crashes (and then *another* crash appears)

**File:** `src/task_tracker/cli.py` → `main`

**Run this**
```bash
python -m pytest tests/test_cli.py::test_done_command_works -vv
```

**What you see**
```
KeyError: 'done'
```

**What should happen**
`done 1` returns `0` and marks task 1 complete.

**Hints (part 1)**
- The subparser is named `"done"` but the dispatch dict key is `"complete"`.
  They must match. (You could rename either side — which is cleaner? Why?)

### The hidden second crash (this is the important lesson)

Fix bug 7, then run the full CLI flow:

```bash
python -m pytest tests/test_cli.py -vv
```

You'll now hit:

```
TypeError: unsupported format string passed to NoneType.__format__
```

inside `format_task()` in `cli.py`.

**Why?** Trace it:
1. `add` saves tasks with `to_dict()` → **no `id`** (bug #2).
2. `list` (a new process) calls `load()` → `from_dict()` reads `id: None`.
3. `format_task` does `f"{task.id:>3}"` → formatting `None` → `TypeError`.

This is exactly what happens in real programs: **one missing field in
serialization causes a crash in a completely unrelated command.** Fix the root
cause (bug #2), not the symptom (`cli.py`). Run the whole suite to confirm
nothing else is broken.

**Reflection** (put in SUBMISSION.md): explain in 2–3 sentences why fixing
`to_dict()` fixed the `list` command even though you never touched `cli.py`.

---

## When everything is green

```
python -m pytest
# ............. 21 passed
```

Then do the stretch goals in WALKTHROUGH.md §7, and fill in `SUBMISSION.md`.

Stuck for more than ~20 minutes on one bug? Open `solutions/` and compare — but
write down what confused you first. That note is the real learning.
