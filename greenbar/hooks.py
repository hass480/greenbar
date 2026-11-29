from greenbar.safety import inside_project, is_test_file

PATH_TOOLS = {"read_file", "edit_file"}  # tools that take a `path` argument


def pre_tool_use(project_dir: str, name: str, args: dict) -> str | None:
    """Runs BEFORE every tool. Return an error string to block it, or None to allow."""
    path = args.get("path")
    if name in PATH_TOOLS and isinstance(path, str):
        if not inside_project(project_dir, path):
            return f"error: blocked: '{path}' is outside the project"
        if name == "edit_file" and is_test_file(path):
            return f"error: blocked: '{path}' is a test file. Fix the code, not the tests."
    return None


def post_tool_use(name: str, args: dict, output: str, events: list) -> None:
    """Runs AFTER every tool. For now it just records what happened."""
    events.append({
        "tool": name,
        "args": args,
        "ok": not output.startswith("error"),
    })
