import hashlib
import re
from pathlib import Path

from greenbar.safety import is_test_file
from greenbar.tools import run_tests, SKIP_DIRS


def snapshot_tests(project_dir: str) -> dict:
    """Fingerprint every test file: {path: sha256 hash of its bytes}."""
    root = Path(project_dir)
    snap = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_file() and is_test_file(str(rel)) and not any(x in SKIP_DIRS for x in rel.parts):
            snap[str(rel)] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def all_passed(test_output: str) -> bool:
    """True if run_tests output says at least one test ran and none failed."""
    m = re.match(r"passed: (\d+), failed: (\d+)", test_output)
    return m is not None and int(m.group(1)) > 0 and int(m.group(2)) == 0


def verify(project_dir: str, baseline: dict) -> tuple[bool, str]:
    """The harness's own check. Returns (passed, reason). Trusts nothing Claude said."""
    if snapshot_tests(project_dir) != baseline:
        return False, "test files were changed; the fix must not touch tests"
    result = run_tests(project_dir)
    if snapshot_tests(project_dir) != baseline:   # check AGAIN: did running the code change tests?
        return False, "test files changed while the tests ran; the code must not modify tests"
    if all_passed(result):
        return True, result.splitlines()[0]
    return False, result
