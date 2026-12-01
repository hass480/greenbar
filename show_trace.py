"""Print a trace as a readable timeline.

Usage (from the repo root):
    python show_trace.py                            # the newest run
    python show_trace.py runs/<run>/trace.jsonl     # a specific trace
    python show_trace.py runs/<run>                 # or its run folder
"""
import json
import sys
from pathlib import Path

from greenbar.config import RUNS_DIR


def newest_trace() -> Path:
    traces = sorted(Path(RUNS_DIR).rglob("trace.jsonl"), key=lambda p: p.stat().st_mtime)
    if not traces:
        sys.exit(f"no traces in {RUNS_DIR}/ yet: run run.py or bench.py first")
    return traces[-1]


def first_line(text: str, width: int = 90) -> str:
    line = (text or "").strip().splitlines()[0] if (text or "").strip() else ""
    return line if len(line) <= width else line[:width] + "..."


path = Path(sys.argv[1]) if len(sys.argv) > 1 else newest_trace()
if path.is_dir():
    path = path / "trace.jsonl"
print(f"trace: {path}\n")

for raw in path.read_text().splitlines():
    e = json.loads(raw)
    kind = e["event"]
    if kind in ("start", "resume"):
        if kind == "resume":
            print(f"\n---- RESUMED after {e['turns_so_far']} turns ----")
        print(f"{kind.upper():<6} model={e['model']}  cap=${e['max_cost_usd']}  max_turns={e['max_turns']}")
        print(f"       first test run: {first_line(e['first_tests'])}")
    elif kind == "claude":
        print(f"\nturn {e['turn']:>2}  CLAUDE  {e['stop_reason']:<10} "
              f"in={e['tokens_in']:<6} out={e['tokens_out']:<5} total=${e['cost_so_far']:.4f}")
        if e["said"].strip():
            print(f"         says: {first_line(e['said'])}")
    elif kind == "tool":
        flag = "BLOCKED " if e["blocked"] else ""
        print(f"         {flag}{e['name']}({e['args']})")
        print(f"           -> {first_line(e['output'])}")
    elif kind == "verify":
        verdict = "ACCEPTED" if e["ok"] else "REJECTED"
        print(f"         VERIFIER {verdict}: {first_line(e['reason'])}")
    elif kind == "compact":
        print(f"\n         COMPACTED {e['messages_before']} messages -> {e['messages_after']}")
        print(f"           summary: {first_line(e['summary'])}")
    elif kind == "approval":
        print(f"\nAPPROVAL  {e['decision']}  files={e['files']}")
    elif kind == "end":
        print(f"\nEND    status={e['status']}  turns={e['turns']}  blocked={e['blocked']}  "
              f"false_dones={e['false_dones']}  compactions={e.get('compactions', 0)}  cost=${e['cost_usd']:.4f}")
