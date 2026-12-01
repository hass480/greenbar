import json

from greenbar.trace import clip

SUMMARY_PROMPT = """You compress the work log of a coding agent that is fixing failing tests.
Write a summary the agent can continue from: files it looked at (only the relevant parts),
what it changed, what it tried that failed, the latest test results, and its current theory
of the bug. Facts only, under 200 words."""


def render(messages: list) -> str:
    """Turn messages into a plain-text log for the summarizer."""
    lines = []
    for m in messages:
        if isinstance(m["content"], str):
            lines.append(f"[{m['role']}] {clip(m['content'], 1500)}")
            continue
        for b in m["content"]:
            if b["type"] == "text":
                lines.append(f"[agent says] {b['text']}")
            elif b["type"] == "tool_use":
                lines.append(f"[agent calls] {b['name']}({json.dumps(b['input'])})")
            elif b["type"] == "tool_result":
                lines.append(f"[tool result] {clip(str(b['content']), 1500)}")
    return "\n".join(lines)


def compact(client, model: str, first_text: str, old_summary: str,
            messages: list, keep_last: int):
    """Replace old turns with a summary. Returns (messages, summary, usage).

    Keeps the first message (the task) and the last `keep_last` exchanges exactly.
    Cuts only between exchanges, so every tool_use keeps its tool_result.
    """
    cut = len(messages) - 2 * keep_last          # first kept message
    if cut <= 1 or messages[cut]["role"] != "assistant":
        return messages, old_summary, None       # nothing old enough, or not a safe cut point
    log = render(messages[1:cut])
    if old_summary:
        log = f"[earlier summary] {old_summary}\n{log}"
    response = client.messages.create(
        model=model, max_tokens=1000, system=SUMMARY_PROMPT,
        messages=[{"role": "user", "content": log}],
    )
    summary = "".join(b.text for b in response.content if b.type == "text")
    first = {"role": "user", "content":
             f"{first_text}\n\nSummary of your earlier work "
             f"(older turns were removed to save space):\n{summary}"}
    return [first] + messages[cut:], summary, response.usage
