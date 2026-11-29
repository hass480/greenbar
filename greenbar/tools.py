from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def read_file(project_dir: str, path: str) -> str:
    """Return the file's text, or an error string. Never raises."""
    full = Path(project_dir) / path
    if not full.exists():
        return f"error: {path} not found"
    if not full.is_file():
        return f"error: {path} is a directory, not a file"
    try:
        return full.read_text()
    except Exception as e:
        return f"error: could not read {path}: {e}"


READ_FILE_SCHEMA = {
    "name": "read_file",
    "description": (
        "Read a file in the project. `path` is relative to the project root, "
        "e.g. 'calc.py'. Returns the full file text, or a string starting "
        "with 'error:' if the file can't be read."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "File path relative to the project root",
            }
        },
        "required": ["path"],
    },
}


SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache"}


def list_files(project_dir: str) -> str:
    """Return every file in the project, one relative path per line."""
    root = Path(project_dir)
    if not root.is_dir():
        return f"error: project folder {project_dir} not found"
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if p.is_file() and not any(part in SKIP_DIRS for part in rel.parts):
            files.append(str(rel))
    if not files:
        return "(project is empty)"
    return "\n".join(files)


LIST_FILES_SCHEMA = {
    "name": "list_files",
    "description": (
        "List every file in the project (skips .git, .venv, caches). "
        "Takes no input. Returns one path per line, relative to the project root."
    ),
    "input_schema": {"type": "object", "properties": {}},
}


def edit_file(project_dir: str, path: str, old_text: str, new_text: str) -> str:
    """Replace exactly one occurrence of old_text with new_text. Never raises."""
    full = Path(project_dir) / path
    if not full.is_file():
        return f"error: {path} not found"
    if not old_text:
        return "error: old_text is empty"
    try:
        text = full.read_text()
    except Exception as e:
        return f"error: could not read {path}: {e}"
    count = text.count(old_text)
    if count == 0:
        return f"error: old_text not found in {path}. Read the file and copy the text exactly."
    if count > 1:
        return (
            f"error: old_text appears {count} times in {path}. "
            "Include more surrounding lines so it matches exactly once."
        )
    full.write_text(text.replace(old_text, new_text, 1))
    return f"ok: edited {path}"


EDIT_FILE_SCHEMA = {
    "name": "edit_file",
    "description": (
        "Edit a file by replacing old_text with new_text. old_text must match the "
        "file EXACTLY (including spaces/indentation) and appear exactly once; "
        "include surrounding lines if needed. Returns 'ok: ...' or 'error: ...'."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "File path relative to the project root",
            },
            "old_text": {"type": "string", "description": "Exact text to replace"},
            "new_text": {"type": "string", "description": "Replacement text"},
        },
        "required": ["path", "old_text", "new_text"],
    },
}


def run_tests(project_dir: str) -> str:
    """Run pytest in the project and return a short summary. Never raises."""
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "report.xml"
        try:
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=short",
                    "-p",
                    "no:cacheprovider",
                    f"--junitxml={report}",
                ],
                cwd=project_dir,
                capture_output=True,
                text=True,
                timeout=60,
            )
        except subprocess.TimeoutExpired:
            return "error: tests took longer than 60s (infinite loop?)"
        except Exception as e:
            return f"error: could not run pytest: {e}"
        if not report.exists():
            return "error: pytest did not run:\n" + (proc.stdout + proc.stderr)[-2000:]
        root = ET.parse(report).getroot()

    passed, failures = 0, []
    for case in root.iter("testcase"):
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        if problem is None:
            if case.find("skipped") is None:
                passed += 1
            continue
        name = f"{case.get('classname')}::{case.get('name')}"
        lines = (problem.text or problem.get("message", "")).strip().splitlines()
        detail = "\n".join(lines[-12:])
        failures.append(f"FAILED {name}\n{detail}")

    if passed == 0 and not failures:
        return "error: no tests found"
    summary = f"passed: {passed}, failed: {len(failures)}"
    if not failures:
        return summary + " (all tests pass)"
    return summary + "\n\n" + "\n\n".join(failures[:10])


RUN_TESTS_SCHEMA = {
    "name": "run_tests",
    "description": (
        "Run the project's pytest tests. Takes no input. Returns 'passed: N, failed: M' "
        "plus, for each failure, the test name and the end of its traceback. "
        "Run it after every edit to check your fix."
    ),
    "input_schema": {"type": "object", "properties": {}},
}
