# Week 1 Submission

Fill this in before Friday. Keep each answer short but in your own words.

**Name:** _______________
**Date submitted:** _______________

---

## Results

Paste the last line of `python -m pytest`:

```
```

## Per-bug notes

For each bug: what was wrong, and how you fixed it. One or two sentences each.

**#1 Case-insensitive priority:**
- Cause:
- Fix:

**#2 `to_dict` missing id:**
- Cause:
- Fix:

**#3 `created_on` parsing:**
- Cause:
- Fix:

**#4 Duplicate ids:**
- Cause:
- Fix:
- How did you handle ids after `load()`?

**#5 Tag filtering:**
- Cause:
- Fix:

**#6 `save()` missing dirs:**
- Cause:
- Fix:

**#7 `done` command / cascade crash:**
- Cause (first crash):
- Fix:
- Reflection — why did fixing `to_dict()` fix `list`, which you never edited?:

## Pytest skills you actually used

Check the ones you used this week:

- [ ] `pytest -x`
- [ ] `pytest -vv`
- [ ] Ran a single test by node id (`tests/test_x.py::test_y`)
- [ ] Used `-k` to filter by name (`pytest -k priority`)
- [ ] Read a traceback top-to-bottom to find the failing line
- [ ] Used `breakpoint()` or `python -m pdb`

## Stretch goals

- [ ] S1 `list --sort priority` (+ my own test)
- [ ] S2 `stats` command
- [ ] S3 atomic save

## What confused you most this week?


## One thing you want to learn next

