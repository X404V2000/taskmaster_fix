"""Shared helpers for the weekly debugging exercises' regression tests."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_fixed(week_dir: str):
    """Import ``<week_dir>/fixed.py`` as a module.

    Week folders are named ``YYYY-MM-DD_topic`` so they can't be imported with
    a normal ``import`` statement; loading by file path avoids renaming the
    folders or adding ``sys.path`` hacks.
    """
    path = REPO_ROOT / week_dir / "fixed.py"
    assert path.is_file(), f"missing {path}"

    module_name = f"fixed_{week_dir.replace('-', '_')}"
    if module_name in sys.modules:
        return sys.modules[module_name]

    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[module_name]
        raise
    return module


@pytest.fixture
def tasks_module():
    return load_fixed("2026-08-14_taskmaster")


@pytest.fixture
def login_module():
    return load_fixed("2026-08-21_login_monitor")
