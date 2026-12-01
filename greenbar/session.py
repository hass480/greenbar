import json
import os
from pathlib import Path


def save_session(path: str, state: dict) -> None:
    """Write the whole run state to disk. Atomic: a crash mid-write can't leave half a file."""
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(state, indent=1))
    os.replace(tmp, path)


def load_session(path: str) -> dict:
    return json.loads(Path(path).read_text())


def block_to_dict(block) -> dict:
    """Turn an SDK content block into a plain dict, so the conversation can be saved as JSON."""
    if block.type == "text":
        return {"type": "text", "text": block.text}
    if block.type == "tool_use":
        return {"type": "tool_use", "id": block.id, "name": block.name, "input": block.input}
    return block.model_dump()


def assistant_message(blocks: list) -> dict:
    """Claude's reply as a saveable message. The API rejects empty text, so drop it."""
    content = [b for b in blocks if not (b["type"] == "text" and not b["text"])]
    return {"role": "assistant", "content": content or [{"type": "text", "text": "(no text)"}]}
