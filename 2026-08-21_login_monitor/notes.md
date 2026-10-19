# Debug Log: Login Monitor

**Date:** 2026-08-21
**Goal:** Flag any IP with 3+ failed login attempts from a parsed log.

## Bug 1: String compared to boolean (`count_failures`)
- **Line(s):** `if attempt["ip"] == ip and attempt["success"] == False:`
- **Root Cause:** `parse_attempts` splits raw CSV lines, so `success` is always a *string* (`"True"` / `"False"`), never a Python boolean. Comparing a string to the boolean `False` is always `False`, so every failure count silently came back as `0`.
- **Fix:** Compare to the string instead ... `attempt["success"] == "False"`.
- **This was the main bug** ... everything downstream (alerts, summary count) was wrong because of it.

## Bug 2: Off-by-one on the threshold (`flag_suspicious`)
- **Line(s):** `if fail_count > threshold:`
- **Root Cause:** With `threshold = 3`, `>` requires *more than* 3 failures (4+) to trigger an alert. The spec says "3 or more."
- **Fix:** Changed to `>=`.

## Bug 3: Mutable default argument (`build_alert`)
- **Line(s):** `def build_alert(ip, count: int, tags={}) -> Dict:`
- **Root Cause:** Default argument values in Python are created *once*, when the function is defined ... not fresh on every call. Using a mutable `{}` as a default means every call that doesn't pass `tags` explicitly shares and mutates the *same* dictionary. In a loop calling `build_alert` multiple times, this silently leaks data between calls.
- **Fix:** `tags: Dict = None`, then `if tags is None: tags = {}` inside the function body ... a fresh dict every call.

## Bug 4: Silent exception swallowing (`main`)
- **Line(s):** `except Exception: pass`
- **Root Cause:** Catches every possible error and does nothing ... if any of the above bugs had raised an exception instead of failing silently, this would have hidden it completely, making debugging much harder.
- **Fix:** `except Exception as e: print(f"Error: {e}")` ... errors are now visible.

## Refactor (not a bug, but done alongside the fixes)
`count_failures` was rewritten from an O(n²) approach (re-scanning the full attempt list once per unique IP inside `flag_suspicious`) into a single-pass version using `collections.defaultdict`, returning failure counts for every IP at once. Cleaner and faster on larger logs.

---

## Corrections to my first pass at these notes

My initial read misdiagnosed a few things ... worth recording so I don't repeat the same misreads:

- I flagged `parse_attempts`'s parameter as "missing/undefined." It wasn't ... `log_lines` was a properly defined parameter, just renamed to `raw_log` in the fixed version. That rename fixed nothing; I was looking at the wrong function for the real bug (Bug 1, above, was actually in `count_failures`).
- I flagged `attempts` and `ip` in `count_failures` as "not defined." They were defined correctly as parameters ... the actual problem was the `== False` comparison, not missing variables.
- I flagged `tags` in `build_alert` as "not defined." It was defined (via the `{}` default) ... the real problem was that it was a *mutable* default shared across calls, which is a much less obvious bug than "undefined."
- My original fix list only documented the `count_failures` refactor. It didn't record that I'd also fixed the string/boolean comparison, the `>`/`>=` threshold bug, or the bare `except: pass` ... all three were fixed in the code but never written up.

Lesson: name the actual mechanism of the bug (type mismatch, off-by-one, mutable default, silent exception) rather than a vague "not defined" ... it's more accurate and it's what actually helps when reviewing this later.

---

## Follow-up pass (2026-10-19)

Writing regression tests for the four fixes turned up some remaining
weaknesses in the "fixed" version:

## Bug 5: `build_alert` still mutated the caller's dict
- **Line(s):** `tags["ip"] = ip` / `tags["failed_count"] = count`
- **Root Cause:** The mutable-default fix from the first pass stopped one shared
  dict leaking *between calls*, but the function still wrote into whatever dict
  the caller passed in. If a caller kept a tag dict around and reused it, it
  would now contain `ip`/`failed_count` from a previous alert — same class of
  bug, one layer out.
- **Fix:** `alert = dict(tags) if tags else {}` ... the function never touches
  the caller's object.
- **Regression test:** `test_build_alert_does_not_mutate_caller_tags`.

## Bug 6: Alert output order was not deterministic
- **Line(s):** `for ip, fail_count in failure_counts.items()`
- **Root Cause:** Dict iteration order is insertion order (first-seen IP), so
  the same log read in a different order — or a different Python implementation
  — could print alerts in a different order. Harmless for a human reading it,
  dangerous if you ever diff the output in a test or compare two runs.
- **Fix:** sort alerts by descending failure count, then IP:
  `alerts.sort(key=lambda a: (-a["failed_count"], a["ip"]))`.
- **Regression test:** `test_alert_order_is_deterministic` (feeds the same log
  forwards and backwards and asserts identical output).

## Bug 7: Malformed log lines crashed the whole run
- **Line(s):** `ip, username, success, timestamp = line.split(",")`
- **Root Cause:** A line with the wrong number of fields raised a bare
  `ValueError` with a useless message, losing any alerts already computed. A
  blank trailing line in a real file did the same thing.
- **Fix:** `parse_attempts` skips blank lines and raises a `ValueError` that
  names the line number and content. `main` catches `ValueError`/`OSError`,
  prints to stderr, and exits with status `1` instead of printing a message to
  stdout and exiting `0`.
- **Decision:** deliberately *fail* on malformed lines rather than skip them.
  In a security monitor, silently skipping a line means under-counting failed
  logins, which is exactly the wrong failure mode. A parser error should be loud.
- **Regression test:** `test_main_reports_malformed_line_on_stderr`.

## Also improved
- `fixed.py` now accepts a log file (`python3 fixed.py auth.log`) and uses
  `utf-8-sig`, which tolerates the BOM Windows-exported logs often carry. With
  no argument it falls back to the built-in `RAW_LOG` sample.
- `render_report()` separates formatting from `main()`, so the exact expected
  output is asserted in one place.
- `main()` returns an exit status (`0` success, `1` parse/IO error, `2` usage
  error) instead of `None`.

## Summary

| # | Bug                                       | Type                   | Fixed?            |
|---|-------------------------------------------|------------------------|-------------------|
| 1 | `success == False` (string vs bool)       | Type/comparison error  | Done (2026-08-21) |
| 2 | `>` instead of `>=` on threshold          | Off-by-one             | Done (2026-08-21) |
| 3 | Mutable default arg in `build_alert`      | Classic Python trap    | Done (2026-08-21) |
| 4 | Bare `except: pass`                       | Silent failure         | Done (2026-08-21) |
| 5 | `build_alert` mutates caller's dict       | Aliasing / side effect | Done (2026-10-19) |
| 6 | Alert order not deterministic             | Reproducibility        | Done (2026-10-19) |
| 7 | Malformed line crashes the run            | Input validation       | Done (2026-10-19) |
