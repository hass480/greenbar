import anthropic

from greenbar.config import MAX_COST_USD, MAX_TURNS, cost_usd
from greenbar.hooks import pre_tool_use, post_tool_use
from greenbar.tools import (
    read_file, list_files, edit_file, run_tests,
    READ_FILE_SCHEMA, LIST_FILES_SCHEMA, EDIT_FILE_SCHEMA, RUN_TESTS_SCHEMA,
)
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


def run_agent(project_dir: str, task: str, model: str, max_turns: int = MAX_TURNS,
              max_cost_usd: float | None = MAX_COST_USD, trace_path: str | None = None,
              verbose: bool = True) -> dict:
    """Run the agent until the verifier accepts, or a budget runs out.

    max_cost_usd=None turns the dollar cap off (e.g. for fake models with no price).
    """
    if max_cost_usd is not None:
        cost_usd(model, 0, 0)                # fail early if the model has no price
    client = anthropic.Anthropic()
    tracer = Tracer(trace_path)
    log = print if verbose else (lambda *args: None)

    baseline = snapshot_tests(project_dir)   # fingerprint the tests BEFORE anything runs
    events = []                              # filled by post_tool_use
    blocked = 0                              # how many calls pre_tool_use stopped
    false_dones = 0                          # times Claude said "done" and the verifier disagreed
    tokens_in = tokens_out = 0
    cost = 0.0

    def finish(status: str, message: str, turns: int) -> dict:
        tracer.log("end", status=status, turns=turns, blocked=blocked,
                   false_dones=false_dones, cost_usd=round(cost, 5))
        return {"status": status, "message": message, "turns": turns,
                "blocked": blocked, "false_dones": false_dones, "events": events,
                "input_tokens": tokens_in, "output_tokens": tokens_out,
                "cost_usd": cost}

    # A fixed first step doesn't need the model: the harness runs the tests itself.
    first_results = run_tests(project_dir)
    tracer.log("start", model=model, task=task, project=project_dir,
               max_turns=max_turns, max_cost_usd=max_cost_usd, first_tests=clip(first_results))
    messages = [{"role": "user", "content":
                 f"{task}\n\nCurrent test results (run by the harness):\n{first_results}"}]

    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model=model, max_tokens=4096, system=SYSTEM_PROMPT,
            tools=SCHEMAS, messages=messages,
        )
        tokens_in += response.usage.input_tokens
        tokens_out += response.usage.output_tokens
        if max_cost_usd is not None:
            cost = cost_usd(model, tokens_in, tokens_out)
        said = "".join(b.text for b in response.content if b.type == "text")
        tracer.log("claude", turn=turn, stop_reason=response.stop_reason,
                   tokens_in=response.usage.input_tokens,
                   tokens_out=response.usage.output_tokens,
                   cost_so_far=round(cost, 5), said=said)
        messages.append({"role": "assistant", "content": response.content})

        # Budget: stop as soon as the run has spent more than the cap.
        if max_cost_usd is not None and cost > max_cost_usd:
            log(f"[turn {turn}] over budget: ${cost:.4f} > ${max_cost_usd}")
            return finish("over_budget", f"spent ${cost:.4f}, cap is ${max_cost_usd}", turn)

        # Reply cut off by max_tokens: a half-written tool call can't be run, and
        # the API rejects a tool_use with no matching tool_result. Keep only the text.
        if response.stop_reason == "max_tokens":
            text = [b for b in response.content if b.type == "text" and b.text]
            messages[-1] = {"role": "assistant",
                            "content": text or [{"type": "text", "text": "(reply cut off)"}]}
            messages.append({"role": "user", "content":
                "Your last reply was cut off because it was too long. "
                "Make smaller edits, one at a time."})
            log(f"[turn {turn}] reply cut off (max_tokens); asked for smaller steps")
            continue

        # Claude says it's done -> the VERIFIER decides, not Claude.
        if response.stop_reason != "tool_use":
            ok, reason = verify(project_dir, baseline)
            tracer.log("verify", turn=turn, ok=ok, reason=clip(reason))
            if ok:
                log(f"\n[verified after {turn} turns: {reason}]")
                return finish("fixed", said, turn)
            false_dones += 1
            log(f"[turn {turn}] verifier REJECTED 'done': {reason.splitlines()[0]}")
            messages.append({"role": "user", "content":
                f"The harness re-ran its checks and your work is NOT done:\n{reason}\n"
                "Keep working."})
            continue

        results = []
        for block in response.content:
            if block.type == "tool_use":
                log(f"[turn {turn}] {block.name}({block.input})")
                block_reason = pre_tool_use(project_dir, block.name, block.input)
                if block_reason:
                    blocked += 1
                    output = block_reason            # the tool never runs
                else:
                    output = run_tool(project_dir, block.name, block.input)
                post_tool_use(block.name, block.input, output, events, tracer, turn)
                log(f"    -> {output.splitlines()[0] if output else '(empty)'}")
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": output})
        messages.append({"role": "user", "content": results})

    return finish("max_turns", f"hit max_turns ({max_turns})", max_turns)
