import hashlib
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


def verify(project_dir: str, baseline: dict) -> tuple[bool, str]:
    """The harness's own check. Returns (passed, reason). Trusts nothing Claude said."""
    if snapshot_tests(project_dir) != baseline:
        return False, "test files were changed; the fix must not touch tests"
    result = run_tests(project_dir)
    if snapshot_tests(project_dir) != baseline:   # check AGAIN: did running the code change tests?
        return False, "test files changed while the tests ran; the code must not modify tests"
    first_line = result.splitlines()[0]
    if first_line.startswith("passed:") and first_line.split("failed: ")[1].startswith("0"):
        return True, first_line
    return False, result
