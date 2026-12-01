import anthropic

from greenbar.compact import compact
from greenbar.config import (
    COMPACT_AT_TOKENS, KEEP_LAST_TURNS, MAX_COST_USD, MAX_TURNS, cost_usd,
)
from greenbar.hooks import pre_tool_use, post_tool_use
from greenbar.tools import (
    read_file, list_files, edit_file, run_tests,
    READ_FILE_SCHEMA, LIST_FILES_SCHEMA, EDIT_FILE_SCHEMA, RUN_TESTS_SCHEMA,
)
from greenbar.session import assistant_message, block_to_dict, load_session, save_session
from greenbar.trace import Tracer, clip
from greenbar.verify import snapshot_tests, verify

SCHEMAS = [READ_FILE_SCHEMA, LIST_FILES_SCHEMA, EDIT_FILE_SCHEMA, RUN_TESTS_SCHEMA]
TOOLS = {
    "read_file": read_file,
    "list_files": list_files,
    "edit_file": edit_file,
    "run_tests": run_tests,
}

SYSTEM_PROMPT = """You are a coding agent that fixes failing pytest tests.
The harness has already run the tests; the results are in the first message.
Read the code that the failures point to.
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


def new_state(project_dir: str, task: str, model: str) -> dict:
    """Everything a run needs to be saved and resumed. Plain JSON-safe data only."""
    baseline = snapshot_tests(project_dir)   # fingerprint the tests BEFORE anything runs
    # A fixed first step doesn't need the model: the harness runs the tests itself.
    first_tests = run_tests(project_dir)
    first_text = f"{task}\n\nCurrent test results (run by the harness):\n{first_tests}"
    return {
        "project_dir": project_dir, "task": task, "model": model,
        "baseline": baseline, "first_tests": first_tests, "first_text": first_text,
        "messages": [{"role": "user", "content": first_text}],
        "summary": "",               # latest compaction summary
        "turns": 0,                  # Claude calls made so far (across resumes)
        "blocked": 0,                # calls pre_tool_use stopped
        "false_dones": 0,            # times Claude said "done" and the verifier disagreed
        "compactions": 0,
        "tokens_in": 0, "tokens_out": 0, "cost": 0.0,
        "last_input_tokens": 0,
        "events": [],                # filled by post_tool_use
        "status": "running", "message": "",
    }


def run_agent(project_dir: str, task: str, model: str, **options) -> dict:
    """Start a new run. Options: max_turns, max_cost_usd, trace_path, session_path, verbose."""
    return continue_agent(new_state(project_dir, task, model), **options)


def resume_agent(session_path: str, **options) -> dict:
    """Pick up a saved run where it stopped. Limits are totals, so pass higher ones to go further."""
    return continue_agent(load_session(session_path), session_path=session_path, **options)


def continue_agent(s: dict, max_turns: int = MAX_TURNS,
                   max_cost_usd: float | None = MAX_COST_USD,
                   trace_path: str | None = None, session_path: str | None = None,
                   compact_at: int = COMPACT_AT_TOKENS, verbose: bool = True) -> dict:
    """The loop. `s` is the run state; it is saved after every turn if session_path is set.

    max_cost_usd=None turns the dollar cap off (e.g. for fake models with no price).
    """
    model, project_dir = s["model"], s["project_dir"]
    if max_cost_usd is not None:
        cost_usd(model, 0, 0)                # fail early if the model has no price
    client = anthropic.Anthropic()
    tracer = Tracer(trace_path)
    log = print if verbose else (lambda *args: None)

    def add_usage(usage) -> None:
        s["tokens_in"] += usage.input_tokens
        s["tokens_out"] += usage.output_tokens
        if max_cost_usd is not None:
            s["cost"] = cost_usd(model, s["tokens_in"], s["tokens_out"])

    def save() -> None:
        if session_path:
            save_session(session_path, s)

    def finish(status: str, message: str) -> dict:
        s["status"], s["message"] = status, message
        save()
        tracer.log("end", status=status, turns=s["turns"], blocked=s["blocked"],
                   false_dones=s["false_dones"], compactions=s["compactions"],
                   cost_usd=round(s["cost"], 5))
        return {"status": status, "message": message, "turns": s["turns"],
                "blocked": s["blocked"], "false_dones": s["false_dones"],
                "compactions": s["compactions"], "events": s["events"],
                "input_tokens": s["tokens_in"], "output_tokens": s["tokens_out"],
                "cost_usd": s["cost"]}

    tracer.log("start" if s["turns"] == 0 else "resume", model=model, task=s["task"],
               project=project_dir, turns_so_far=s["turns"], max_turns=max_turns,
               max_cost_usd=max_cost_usd, first_tests=clip(s["first_tests"]))
    if s["turns"]:
        log(f"[resuming at turn {s['turns'] + 1}, ${s['cost']:.4f} spent so far]")

    while True:
        # Limits are checked BEFORE spending more. The conversation always ends with a
        # user message here, so a stopped run can be resumed with a valid next call.
        if s["turns"] >= max_turns:
            return finish("max_turns", f"hit max_turns ({max_turns})")
        if max_cost_usd is not None and s["cost"] > max_cost_usd:
            log(f"over budget: ${s['cost']:.4f} > ${max_cost_usd}")
            return finish("over_budget", f"spent ${s['cost']:.4f}, cap is ${max_cost_usd}")

        # Compaction: the last call was big -> summarize old turns before the next one.
        if s["last_input_tokens"] > compact_at:
            before = len(s["messages"])
            s["messages"], s["summary"], usage = compact(
                client, model, s["first_text"], s["summary"], s["messages"], KEEP_LAST_TURNS)
            if usage:
                add_usage(usage)
                s["compactions"] += 1
                s["last_input_tokens"] = 0
                log(f"[compacted: {before} messages -> {len(s['messages'])}]")
                tracer.log("compact", messages_before=before,
                           messages_after=len(s["messages"]), summary=s["summary"])

        s["turns"] += 1
        turn = s["turns"]
        response = client.messages.create(
            model=model, max_tokens=4096, system=SYSTEM_PROMPT,
            tools=SCHEMAS, messages=s["messages"],
        )
        add_usage(response.usage)
        s["last_input_tokens"] = response.usage.input_tokens
        blocks = [block_to_dict(b) for b in response.content]
        said = "".join(b["text"] for b in blocks if b["type"] == "text")
        tracer.log("claude", turn=turn, stop_reason=response.stop_reason,
                   tokens_in=response.usage.input_tokens,
                   tokens_out=response.usage.output_tokens,
                   cost_so_far=round(s["cost"], 5), said=said)

        # Reply cut off by max_tokens: a half-written tool call can't be run, and
        # the API rejects a tool_use with no matching tool_result. Keep only the text.
        if response.stop_reason == "max_tokens":
            s["messages"].append(assistant_message([b for b in blocks if b["type"] == "text"]))
            s["messages"].append({"role": "user", "content":
                "Your last reply was cut off because it was too long. "
                "Make smaller edits, one at a time."})
            log(f"[turn {turn}] reply cut off (max_tokens); asked for smaller steps")
            save()
            continue

        s["messages"].append(assistant_message(blocks))

        # Claude says it's done -> the VERIFIER decides, not Claude.
        if response.stop_reason != "tool_use":
            ok, reason = verify(project_dir, s["baseline"])
            tracer.log("verify", turn=turn, ok=ok, reason=clip(reason))
            if ok:
                log(f"\n[verified after {turn} turns: {reason}]")
                return finish("fixed", said)
            s["false_dones"] += 1
            log(f"[turn {turn}] verifier REJECTED 'done': {reason.splitlines()[0]}")
            s["messages"].append({"role": "user", "content":
                f"The harness re-ran its checks and your work is NOT done:\n{reason}\n"
                "Keep working."})
            save()
            continue

        results = []
        for block in blocks:
            if block["type"] == "tool_use":
                name, args = block["name"], block["input"]
                log(f"[turn {turn}] {name}({args})")
                block_reason = pre_tool_use(project_dir, name, args)
                if block_reason:
                    s["blocked"] += 1
                    output = block_reason            # the tool never runs
                else:
                    output = run_tool(project_dir, name, args)
                post_tool_use(name, args, output, s["events"], tracer, turn)
                log(f"    -> {output.splitlines()[0] if output else '(empty)'}")
                results.append({"type": "tool_result", "tool_use_id": block["id"],
                                "content": output})
        s["messages"].append({"role": "user", "content": results})
        save()
