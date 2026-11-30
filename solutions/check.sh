#!/usr/bin/env bash
# Temporarily apply the reference solutions, run the tests, then restore
# whatever the student currently has in src/. Never leaves your work clobbered.
set -euo pipefail

cd "$(dirname "$0")/.."
SRC="src/task_tracker"
BACKUP="$(mktemp -d)"

echo "==> backing up your current source to $BACKUP"
cp "$SRC/models.py" "$BACKUP/models.py"
cp "$SRC/store.py"  "$BACKUP/store.py"
cp "$SRC/cli.py"    "$BACKUP/cli.py"

restore() {
  cp "$BACKUP/models.py" "$SRC/models.py"
  cp "$BACKUP/store.py"  "$SRC/store.py"
  cp "$BACKUP/cli.py"    "$SRC/cli.py"
  echo "==> restored your source"
}
trap restore EXIT

echo "==> applying reference solutions"
cp solutions/models_solution.py "$SRC/models.py"
cp solutions/store_solution.py  "$SRC/store.py"
cp solutions/cli_solution.py    "$SRC/cli.py"

echo "==> running tests against solutions"
./.venv/bin/python -m pytest -q
echo "==> all tests pass against the reference solution."
