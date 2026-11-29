from pathlib import Path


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
            "path": {"type": "string", "description": "File path relative to the project root"}
        },
        "required": ["path"],
    },
}
