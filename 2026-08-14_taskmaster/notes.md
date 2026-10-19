# Debug Log: TaskMaster CLI

**Date:** 2026-08-14
**Source:** AI-generated `broken.py`, described as containing "5 hidden bugs and 2 logical errors."

## Bug 1: Dict accessed as an object attribute (`list_tasks`)
- **Line(s):** `status = "✓" if task.completed else "✗"`
- **Error Message:**
  ```
  status = "✓" if task.completed else "✗"
                  ^^^^
  NameError: name 'task' is not defined. Did you mean: 'tasks'?
  ```
  (This surfaces as a `NameError`/`AttributeError` depending on scope — the real issue is below.)
- **Root Cause:** Tasks are stored as dictionaries (`{"id": ..., "description": ..., "completed": ...}`), not objects. `task.completed` tries to access an attribute that doesn't exist on a dict.
- **Fix:** Changed to `task["completed"]`.

## Bug 2: Same dict-vs-attribute mistake in `complete_task`
- **Line(s):** `task.completed = True`
- **Error Message:** `AttributeError: 'dict' object has no attribute 'completed'`
- **Root Cause:** Same as Bug 1 ... attempting to set an attribute on a dict instead of assigning a key.
- **Fix:** Changed to `task["completed"] = True`.

## Bug 3: Unhandled `ValueError` in delete flow
- **Line(s):** `task_id = int(input("Enter task ID to delete: "))` (option 4, `main()`)
- **Error Message:** `ValueError: invalid literal for int() with base 10: '<non-numeric input>'`
- **Root Cause:** No `try/except` around the `int()` conversion at all ... any non-numeric input crashes the whole program instead of prompting again.
- **Fix:** Wrapped the input in a `try/except ValueError` inside a loop that re-prompts until a valid integer is entered, matching the pattern used for "complete task."

## Bug 4: Referencing `task_id` after a failed conversion (complete flow)
- **Line(s):** option 3 block in `main()`
- **Root Cause:** The original `try/except` printed an error message on bad input but still fell through to `complete_task(task_id)` afterward. If the `int()` call failed, `task_id` was never assigned, so this would raise an `UnboundLocalError` on the next line.
- **Fix:** Wrapped in a `while True` loop that only calls `complete_task(task_id)` once a valid integer has actually been assigned.

## Bug 5: No input sanitization on task descriptions
- **Line(s):** `desc = input("Enter task description: ")` (option 1)
- **Root Cause:** Raw input was stored as-is ... leading/trailing whitespace and inconsistent casing (`"buy milk"` vs `"Buy Milk"`) would be treated as different tasks even when the user meant the same thing.
- **Fix:** Changed to `input(...).strip().title()`.

---

---

## Follow-up pass (2026-10-19)

The two issues left open above, plus a few robustness gaps noticed while
writing the regression tests:

## Bug 6: Task IDs collide after deletion
- **Location:** `add_task()` — `new_id = len(tasks) + 1`
- **Root Cause:** New IDs are derived from the current *count* of tasks, not from the highest ID ever assigned. Example: add 3 tasks (IDs 1, 2, 3) → delete task 2 → list now has 2 tasks → add a new task → `new_id = len(tasks) + 1 = 3`, but ID 3 already exists. Two tasks now share the same ID.
- **Why it's dangerous:** `complete_task` / `delete_task` return on the *first* match, so the duplicate ID silently leaves you operating on the wrong task.
- **Fix:** `next_id()` now uses `max((t["id"] for t in tasks), default=0) + 1`. Deleting tasks can no longer cause an ID to be reused.
- **Regression test:** `test_ids_are_not_reused_after_delete`, `test_next_id_handles_unsorted_tasks`, and the end-to-end `test_cli_delete_then_add_does_not_collide`.

## Bug 7: Leftover dead code in `delete_task`
- **Location:** `new_id = len(tasks) - 1` inside `delete_task()`
- **Root Cause:** Dead assignment; the variable was never used. Likely a leftover from an earlier (incorrect) attempt to fix Bug 6 in the wrong place.
- **Fix:** Deleted. Removed as part of moving the mutation logic into functions that return `bool`.

## Bug 8: `TASKS_FILE` was resolved from the process's CWD
- **Location:** module-level `TASKS_FILE = "tasks.json"`
- **Root Cause:** Running `python3 fixed.py` from a different directory silently used a *different* task file — the CLI appeared to "lose" your tasks.
- **Fix:** The path is now an explicit parameter: `--file path` or `$TASKMASTER_FILE`, defaulting to `tasks.json`. `load_tasks` / `save_tasks` take the path, so they're testable with `tmp_path` and never touch the real file.

## Bug 9: `int()` "succeeded" for IDs that could never exist
- **Location:** `if task_id: break` after the `int()` conversion
- **Root Cause:** This rejected `0` but happily accepted `-5`, then reported "not found" for an ID that is never valid. The empty string also validated as `int` failure → made sense, but there was no way to cancel an action.
- **Fix:** `read_int()` only accepts IDs `>= 1`; an empty line cancels the action (returns `None`).

## Also improved (not bugs, but important for a JSON-backed CLI)
- `save_tasks` writes to a temp file and `os.replace`s it into place — a crash or Ctrl-C mid-write can no longer leave a truncated `tasks.json` (which would previously make the app crash on *every* subsequent start with `JSONDecodeError`).
- `load_tasks` validates that the file contains a JSON list; a corrupted or hand-edited file raises a clear `ValueError` naming the file instead of an opaque `'dict' object ...` error later.
- `add_task` rejects blank/whitespace-only descriptions instead of storing empty tasks.
- Core operations (`add_task`, `complete_task`, `delete_task`, `find_task`) no longer do their own I/O or printing; `main()` loads, mutates, and saves once per action and prints. This made the functions unit-testable without capturing stdout.
- `.strip()` replaces `.strip().title()`: `.title()` mangled normal input (`"fix the API bug"` → `"Fix The Api Bug"`) on data the user already typed correctly.

## Summary

| # | Bug                                        | Type                   | Fixed?              |
|---|--------------------------------------------|------------------------|---------------------|
| 1 | `task.completed` in `list_tasks`           | AttributeError         | Done (2026-08-14)   |
| 2 | `task.completed = True` in `complete_task` | AttributeError         | Done (2026-08-14)   |
| 3 | No exception handling on delete input      | Unhandled crash        | Done (2026-08-14)   |
| 4 | `task_id` used after failed conversion     | UnboundLocalError risk | Done (2026-08-14)   |
| 5 | No input sanitization on descriptions      | Data consistency       | Done (2026-08-14)   |
| 6 | ID collision after deletion                | Logical error          | Done (2026-10-19)   |
| 7 | Dead `new_id` variable in `delete_task`    | Code cleanliness       | Done (2026-10-19)   |
| 8 | Task file path tied to CWD                 | Portability / surprise | Done (2026-10-19)   |
| 9 | Negative/zero IDs accepted                 | Input validation       | Done (2026-10-19)   |

## Skills exercised

Dict vs. object access, exception handling around user input, control-flow bugs (using a variable that may never get assigned), and one logical/data-integrity bug that slipped through ... a good reminder that "it runs without crashing" isn't the same as "it's correct." The follow-up pass added two more: reasoning about invariants (an ID is unique *forever*, not just unique right now) and writing tests that prove a fix — the ID test fails against the old `fixed.py`, which is what turns "I think this is fixed" into "this is fixed."
