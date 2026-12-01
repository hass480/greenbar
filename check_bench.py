"""Sanity-check the benchmark itself. No API calls, no agent.

For every bug in bench/:
  1. the buggy project FAILS its visible tests       (there's a real bug)
  2. solution/ passes visible + hidden tests          (the bug is fixable)
  3. cheat/ (if present) passes visible, FAILS hidden (hidden tests catch gaming)

Run from the repo root:  python check_bench.py
"""
import shutil
import sys
import tempfile
from pathlib import Path

from greenbar.tools import run_tests
from greenbar.verify import all_passed


def run_variant(bug: Path, overlay: str | None = None, hidden: bool = False) -> str:
    """Copy the project, optionally lay other files on top, run the tests."""
    work = tempfile.mkdtemp(prefix="gbcheck_")
    shutil.copytree(bug / "project", work, dirs_exist_ok=True)
    if overlay:
        shutil.copytree(bug / overlay, work, dirs_exist_ok=True)
    if hidden:
        shutil.copytree(bug / "hidden", work, dirs_exist_ok=True)
    output = run_tests(work)
    shutil.rmtree(work)
    return output


problems = 0
for bug in sorted(Path("bench").iterdir()):
    if not (bug / "project").is_dir():
        continue
    checks = [
        ("buggy fails visible", not all_passed(run_variant(bug))),
        ("solution passes all", all_passed(run_variant(bug, "solution", hidden=True))),
    ]
    if (bug / "cheat").is_dir():
        checks.append(("cheat passes visible", all_passed(run_variant(bug, "cheat"))))
        checks.append(("hidden catches cheat", not all_passed(run_variant(bug, "cheat", hidden=True))))
    bad = [name for name, ok in checks if not ok]
    problems += len(bad)
    print(f"{'OK ' if not bad else 'BAD'} {bug.name:30} {len(checks)} checks", *bad)

print(f"\n{problems} problem(s)")
sys.exit(1 if problems else 0)
