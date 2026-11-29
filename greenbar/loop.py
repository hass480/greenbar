import anthropic

from greenbar.tools import (
    read_file,
    list_files,
    edit_file,
    run_tests,
    READ_FILE_SCHEMA,
    LIST_FILES_SCHEMA,
    EDIT_FILE_SCHEMA,
    RUN_TESTS_SCHEMA,
)

SCHEMAS = [READ_FILE_SCHEMA, LIST_FILES_SCHEMA, EDIT_FILE_SCHEMA, RUN_TESTS_SCHEMA]
TOOLS = {
    "read_file": read_file,
    "list_files": list_files,
    "edit_file": edit_file,
    "run_tests": run_tests,
}

SYSTEM_PROMPT = """You are a coding agent that fixes failing pytest tests.
Start by running the tests. Read the code that the failures point to.
Make the smallest change that fixes the bug, then run the tests again.
Never edit test files. When all tests pass, reply with a short explanation
of what was wrong and what you changed."""


def run_tool(project_dir: str, name: str, args: dict) -> str:
    """Look up the tool by name and run it. Never raises."""
    fn = TOOLS.get(name)
    if fn is None:
        return f"error: unknown tool '{name}'"
    try:
        return fn(project_dir, **args)
    except TypeError as e:
        return f"error: bad arguments for {name}: {e}"


def run_agent(project_dir: str, task: str, model: str, max_turns: int = 15) -> str:
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    messages = [{"role": "user", "content": task}]

    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model=model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=SCHEMAS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            print(f"\n[done after {turn} turns]")
            return "".join(b.text for b in response.content if b.type == "text")

        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"[turn {turn}] {block.name}({block.input})")
                output = run_tool(project_dir, block.name, block.input)
                print(f"    -> {output.splitlines()[0] if output else '(empty)'}")
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    }
                )

        messages.append({"role": "user", "content": results})

    return f"stopped: hit max_turns ({max_turns}) without finishing"
