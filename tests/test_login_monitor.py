"""Regression tests for 2026-08-21_login_monitor/fixed.py.

Each test maps back to a bug in that week's notes.md.
"""

from __future__ import annotations

import textwrap


# --- Bug 1: "False" is a string, not a boolean -----------------------------


def test_count_failures_counts_failed_attempts_only(login_module):
    attempts = login_module.parse_attempts(login_module.RAW_LOG)
    counts = login_module.count_failures(attempts)

    assert counts == {"41.13.9.201": 3, "105.22.61.4": 4, "8.8.8.8": 1}
    assert 0 not in counts.values()


# --- Bug 2: threshold is inclusive ------------------------------------------


def test_threshold_is_inclusive(login_module):
    attempts = login_module.parse_attempts(login_module.RAW_LOG)
    alerts = login_module.flag_suspicious(attempts, threshold=3)
    ips = [alert["ip"] for alert in alerts]

    assert "41.13.9.201" in ips, "3 failures must trigger at threshold=3"
    assert "8.8.8.8" not in ips, "1 failure must never trigger"

    # Raising the bar by one excludes the exactly-at-threshold IP
    alert_ips_at_four = {
        alert["ip"] for alert in login_module.flag_suspicious(attempts, threshold=4)
    }
    assert alert_ips_at_four == {"105.22.61.4"}


# --- Bug 3: mutable default argument ---------------------------------------


def test_build_alert_does_not_share_state_between_calls(login_module):
    first = login_module.build_alert("1.1.1.1", 3)
    second = login_module.build_alert("2.2.2.2", 5)

    assert first == {"ip": "1.1.1.1", "failed_count": 3}
    assert second == {"ip": "2.2.2.2", "failed_count": 5}
    assert first is not second


def test_build_alert_does_not_mutate_caller_tags(login_module):
    tags = {"severity": "high"}
    alert = login_module.build_alert("1.1.1.1", 3, tags)

    assert alert == {"severity": "high", "ip": "1.1.1.1", "failed_count": 3}
    assert tags == {"severity": "high"}


# --- Expected end-to-end output --------------------------------------------


def test_report_matches_expected_output(login_module, capsys):
    assert login_module.main([]) == 0
    assert capsys.readouterr().out == textwrap.dedent(
        """\
        ALERT: 105.22.61.4 has 4 failed attempts
        ALERT: 41.13.9.201 has 3 failed attempts

        Summary: 2 suspicious IP(s) detected.
        """
    )


def test_alert_order_is_deterministic(login_module):
    attempts = login_module.parse_attempts(login_module.RAW_LOG)
    forward = [(a["ip"], a["failed_count"]) for a in login_module.flag_suspicious(attempts)]
    backward = [
        (a["ip"], a["failed_count"])
        for a in login_module.flag_suspicious(list(reversed(attempts)))
    ]
    assert forward == backward


# --- Bug 4: errors must be visible, not swallowed ---------------------------

def test_main_reports_malformed_line_on_stderr(login_module, tmp_path, capsys):
    log = tmp_path / "auth.log"
    log.write_text("1.2.3.4,admin,False\n", encoding="utf-8")

    assert login_module.main([str(log)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "expected 4 fields, got 3" in captured.err


def test_main_reads_log_file(login_module, tmp_path, capsys):
    log = tmp_path / "auth.log"
    log.write_text(
        "\n".join(
            [
                "10.0.0.1,admin,False,01:00",
                "10.0.0.1,admin,False,01:01",
                "10.0.0.1,admin,False,01:02",
                "",
            ]
        ),
        encoding="utf-8",
    )

    assert login_module.main([str(log)]) == 0
    out = capsys.readouterr().out
    assert "ALERT: 10.0.0.1 has 3 failed attempts" in out
    assert "Summary: 1 suspicious IP(s) detected." in out


def test_main_rejects_extra_arguments(login_module, capsys):
    assert login_module.main(["a.log", "b.log"]) == 2
    assert "Usage:" in capsys.readouterr().err


# --- Parser ----------------------------------------------------------------


def test_parse_attempts_skips_blank_lines_and_strips_fields(login_module):
    attempts = login_module.parse_attempts([" 1.1.1.1 , bob , True , 12:00 ", ""])
    assert attempts == [
        {"ip": "1.1.1.1", "username": "bob", "success": "True", "timestamp": "12:00"}
    ]
