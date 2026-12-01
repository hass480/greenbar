import json
import time
from pathlib import Path


class Tracer:
    """A flight recorder: writes one JSON line per event to a .jsonl file.

    With path=None it records nothing, so code can always call tracer.log().
    """

    def __init__(self, path: str | None = None):
        self.path = Path(path) if path else None
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event: str, **data) -> None:
        if not self.path:
            return
        record = {"time": round(time.time(), 3), "event": event, **data}
        with self.path.open("a") as f:
            f.write(json.dumps(record, default=str) + "\n")


def clip(text: str, limit: int = 500) -> str:
    """Keep traces readable: long tool outputs (whole files) get shortened."""
    return text if len(text) <= limit else text[:limit] + f"... [{len(text)} chars]"
