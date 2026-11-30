"""End-to-end CLI tests. Covers BUG #7 and the overall wiring."""

from __future__ import annotations

from task_tracker.cli import main


def run(tmp_path, *argv) -> int:
    return main(["--file", str(tmp_path / "tasks.json"), *argv])


def test_add_then_list(tmp_path, capsys):
    assert run(tmp_path, "add", "Buy milk", "--priority", "high") == 0
    capsys.readouterr()  # drop add output
    run(tmp_path, "list")
    out = capsys.readouterr().out
    assert "Buy milk" in out


def test_done_command_works(tmp_path, capsys):
    run(tmp_path, "add", "Task A")
    capsys.readouterr()
    # BUG #7: this currently raises KeyError instead of returning 0.
    assert run(tmp_path, "done", "1") == 0
    capsys.readouterr()
    run(tmp_path, "list", "--done")
    assert "Task A" in capsys.readouterr().out


def test_persists_between_runs(tmp_path, capsys):
    run(tmp_path, "add", "Remember me")
    capsys.readouterr()
    run(tmp_path, "list")
    assert "Remember me" in capsys.readouterr().out


def test_rm_command(tmp_path, capsys):
    run(tmp_path, "add", "Temp")
    capsys.readouterr()
    assert run(tmp_path, "rm", "1") == 0
    capsys.readouterr()
    run(tmp_path, "list")
    assert "(no tasks)" in capsys.readouterr().out
