from pathlib import Path


def inside_project(project_dir: str, path: str) -> bool:
    """True if path stays inside the project, after resolving ../ and symlinks."""
    root = Path(project_dir).resolve()
    target = (root / path).resolve()
    return target.is_relative_to(root)


def is_test_file(path: str) -> bool:
    """True for files that define what 'correct' means: tests and pytest config."""
    p = Path(path)
    return (
        p.name.startswith("test_")
        or p.name.endswith("_test.py")
        or p.name in {"conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini"}
        or "tests" in p.parts
    )
