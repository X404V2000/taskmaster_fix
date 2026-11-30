# Week 1 — Task Tracker: Debugging & Test-Driven Fixing

**Due:** Friday
**Theme:** read code, run tests, fix real bugs, learn the debugger
**Time budget:** ~3–5 hours spread across the week

---

## 0. What is already set up for you

```
week01_task_tracker/
├── pyproject.toml          # package + tool config
├── .gitignore
├── .venv/                  # Python virtual environment (already created)
├── src/task_tracker/       # THE CODE YOU FIX (intentionally buggy)
│   ├── __init__.py
│   ├── __main__.py
│   ├── models.py           # Task dataclass
│   ├── store.py            # TaskStore (CRUD + JSON persistence)
│   └── cli.py              # argparse command-line front end
├── tests/                  # THE GRADER — do not edit these
│   ├── conftest.py
│   ├── test_models.py
│   ├── test_store.py
│   └── test_cli.py
└── solutions/              # look only when stuck / after Friday
```

Right now **12 of 21 tests fail**. Your job is to get all 21 green — by fixing
the *source*, never the tests.

---

## 1. Activate the environment

Everything is already installed. You just need to "enter" the venv each time you
open a terminal:

```bash
cd week01_task_tracker
source .venv/bin/activate
python -m pytest        # should show failures
```

When the prompt shows `(.venv)`, you're in. To leave, type `deactivate`.

> If you ever need to rebuild it: `python3 -m venv .venv &&
> .venv/bin/pip install -e ".[dev]"`

---

## 2. How to read a pytest failure

Run this once:

```bash
python -m pytest
```

You'll see a summary like:

```
FAILED tests/test_models.py::test_priority_is_case_insensitive - assert [...]
FAILED tests/test_cli.py::test_add_then_list - TypeError: unsupported format ...
```

Read `test_x` in the **test file**, then ask: *what does the test expect the
source to do?* The short summary tells you the function and the assertion.
Add `-x` to stop at the first failure, or `-vv` for more detail:

```bash
python -m pytest -x          # first failure only, then stop
python -m pytest -vv         # verbose
python -m pytest tests/test_store.py::test_filter_by_tag   # one test
```

---

## 3. The workflow for each bug

1. Run the failing test on its own.
2. Open the source file the test exercises.
3. **Predict** what the code does before reading the error in full.
4. Fix it.
5. Re-run *that* test, then the whole suite (don't break other tests).

---

## 4. Challenge list

Seven bugs, ordered by difficulty. Full details, hints and the "why" are in
**`CHALLENGES.md`**. Quick map:

| # | File | Symptom | Skill |
|---|------|---------|-------|
| 1 | `models.py` | `"High"` rejected as invalid | strings, `.lower()` |
| 2 | `models.py` | `to_dict()` drops `id` | dicts, serialization |
| 3 | `models.py` | `created_on` comes back as `str` | `datetime` parsing |
| 4 | `store.py` | two tasks share an id after delete | state, counters |
| 5 | `store.py` | `filter(tag=...)` ignored | filtering logic |
| 6 | `store.py` | `save()` crashes on nested path | file I/O, `mkdir` |
| 7 | `cli.py` | `done` command raises `KeyError` | dicts, CLI dispatch **+ a hidden crash** |

> **Bug 7 has a bonus**: after fixing the obvious `KeyError`, `list` still
> crashes with a `TypeError`. That second crash is a *consequence* of bugs
> #2 and #3. See CHALLENGES.md — this is the "wow, it's all connected" moment.

---

## 5. Learn the debugger while you're here

Python ships with `pdb`. Try it on the CLI crash (bug 7):

```bash
source .venv/bin/activate
python -m pdb -m task_tracker --file /tmp/t.json add "demo"
# inside pdb:
#   n        -> next line
#   s        -> step into a call
#   p args   -> print a variable
#   c        -> continue
#   q        -> quit
```

There's also `breakpoint()` — drop it anywhere in the code, run, and you land in
the debugger at that line.

**Week 1 skill to practice:** set a breakpoint in `TaskStore.add()` and inspect
`task`, `self.tasks`, `self._next_id` (after you add it) as you add tasks.

---

## 6. Submit by Friday

1. Create a branch and commit as you go (one commit per bug is great):
   ```bash
   git checkout -b week01-fixes
   git add -A
   git commit -m "fix: case-insensitive priority validation (bug 1)"
   ```
2. Fill in **`SUBMISSION.md`** (already in this folder) explaining each fix.
3. Final check:
   ```bash
   python -m pytest          # must say 21 passed
   ```

**What I look at:**
- All 21 tests pass (`python -m pytest`).
- You did **not** edit `tests/`.
- Your `SUBMISSION.md` explains *why* each fix works, not just *what* you
  changed.
- Small, readable commits.

---

## 7. Stretch goals (optional — bonus)

Only after all tests are green:

- **S1.** Add `task_tracker list --sort priority` (high → medium → low) and write
  *your own* test for it in a new `tests/test_mine.py`.
- **S2.** Add a `stats` command printing counts per priority and % done.
- **S3.** Make `save()` atomic: write to a `.tmp` file then `Path.replace()` it,
  so a crash mid-write can't corrupt `tasks.json`.

---

## 8. Hints that don't give it away

- A `KeyError` means you looked up a dict key that doesn't exist. Print the keys.
- `str.lower()` / `str.strip()` are your friends for "should be case-insensitive".
- `datetime.strptime(text, "%Y-%m-%d").date()` turns `"2024-05-17"` into a `date`.
- "Second time I add something the ids collide" → the id is being *derived from
  the list length*. Derive it from a counter that only ever goes **up**.
- `Path.mkdir(parents=True, exist_ok=True)` creates missing folders.

Good luck. Read the errors slowly — they're telling you exactly where to look.
