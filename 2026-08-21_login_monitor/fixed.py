"""
Login Monitor
-------------
Reads a log of login attempts and flags any IP address with
3 or more FAILED attempts as suspicious.

Corrected from the AI-generated ``broken.py``. See ``notes.md`` for the
full bug log.

    python3 fixed.py              # run against the built-in sample log
    python3 fixed.py auth.log     # run against a real file
"""

from __future__ import annotations

import sys
from collections import defaultdict

RAW_LOG = [
    "41.13.9.201,admin,False,09:01",
    "41.13.9.201,admin,False,09:02",
    "41.13.9.201,root,False,09:03",
    "105.22.61.4,admin,False,10:15",
    "105.22.61.4,admin,True,10:16",
    "105.22.61.4,admin,False,10:17",
    "105.22.61.4,admin,False,10:18",
    "105.22.61.4,admin,False,10:19",
    "8.8.8.8,user1,True,11:00",
    "8.8.8.8,user1,False,11:01",
]

FIELDS = ("ip", "username", "success", "timestamp")


def parse_attempts(log_lines: list[str]) -> list[dict]:
    """Parse ``ip,username,success,timestamp`` lines into dicts.

    Blank lines are skipped. Because this is a parser for untrusted input,
    lines with the wrong number of fields raise ValueError naming the line
    instead of silently producing garbage - a malformed log line means the
    log itself is suspect, and quietly ignoring it would under-count failures.
    """
    attempts = []
    for line_number, line in enumerate(log_lines, start=1):
        line = line.strip()
        if not line:
            continue
        parts = line.split(",")
        if len(parts) != len(FIELDS):
            raise ValueError(
                f"line {line_number}: expected {len(FIELDS)} fields, got {len(parts)}: {line!r}"
            )
        attempts.append(dict(zip(FIELDS, (part.strip() for part in parts))))
    return attempts


def count_failures(attempts: list[dict]) -> dict[str, int]:
    """Count FAILED attempts per IP in a single pass.

    ``success`` holds the string ``"True"``/``"False"`` from parsing, so it
    is compared to the string ``"False"`` - comparing to the boolean False
    would never match.
    """
    failures: dict[str, int] = defaultdict(int)
    for attempt in attempts:
        if attempt["success"] == "False":
            failures[attempt["ip"]] += 1
    return dict(failures)


def build_alert(ip: str, count: int, tags: dict | None = None) -> dict:
    """Build an alert dict. Never uses a mutable default (see notes: Bug 3)."""
    alert = dict(tags) if tags else {}
    alert["ip"] = ip
    alert["failed_count"] = count
    return alert


def flag_suspicious(attempts: list[dict], threshold: int = 3) -> list[dict]:
    """Return alerts for every IP with at least ``threshold`` failures."""
    failure_counts = count_failures(attempts)
    alerts = [
        build_alert(ip, count)
        for ip, count in failure_counts.items()
        if count >= threshold
    ]
    # Sort so output is deterministic regardless of dict insertion order
    # (also lets a caller compare output across runs / sources reliably).
    alerts.sort(key=lambda alert: (-alert["failed_count"], alert["ip"]))
    return alerts


def render_report(alerts: list[dict]) -> str:
    """Render the alerts and summary as a single printable string."""
    lines = [
        f"ALERT: {alert['ip']} has {alert['failed_count']} failed attempts"
        for alert in alerts
    ]
    lines.append(f"\nSummary: {len(alerts)} suspicious IP(s) detected.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) > 1:
        print("Usage: fixed.py [logfile]", file=sys.stderr)
        return 2

    if argv:
        # utf-8-sig tolerates Windows-style BOMs exported from SIEM tools
        with open(argv[0], encoding="utf-8-sig") as f:
            log_lines = f.readlines()
    else:
        log_lines = RAW_LOG

    try:
        alerts = flag_suspicious(parse_attempts(log_lines))
    except (ValueError, OSError) as exc:
        # Surface the real error instead of ``except Exception: pass`` (Bug 4)
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(render_report(alerts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
