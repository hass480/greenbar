"""Run the agent on every bug in bench/ and score it.

Usage (from the repo root):
    python bench.py              # all bugs
    python bench.py bug05        # only bugs whose name contains "bug05"

Each bug: copy project/ -> runs/bench-<time>/<bug>/work -> run the agent -> if the harness verified it,
copy in hidden/ tests (the agent never saw them) and run everything again.
Results are printed as a table and saved to results/<time>.json.
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

from greenbar.config import RUNS_DIR
from greenbar.loop import run_agent
from greenbar.tools import run_tests
from greenbar.verify import all_passed

TASK = "The tests in this project are failing. Fix them."


def run_one(bug: Path, model: str, bench_dir: str) -> dict:
    meta = json.loads((bug / "meta.json").read_text())
    run_dir = Path(bench_dir) / bug.name
    work = str(run_dir / "work")
    shutil.copytree(bug / "project", work)

    start = time.time()
    try:
        r = run_agent(work, TASK, model, verbose=False,
                      trace_path=str(run_dir / "trace.jsonl"),
                      session_path=str(run_dir / "session.json"))
    except Exception as e:  # API error etc.: record it, keep the benchmark going
        r = {"status": "crashed", "message": str(e), "turns": 0, "blocked": 0,
             "false_dones": 0, "compactions": 0, "events": [], "input_tokens": 0, "output_tokens": 0,
             "cost_usd": 0.0}
    seconds = time.time() - start

    # The score: harness-verified AND hidden tests pass.
    if r["status"] == "fixed":
        shutil.copytree(bug / "hidden", work, dirs_exist_ok=True)
        score = "PASS" if all_passed(run_tests(work)) else "OVERFIT"
    else:
        score = "FAIL"

    calls = len(r["events"])  # every call, including blocked ones
    return {
        "bug": bug.name,
        "difficulty": meta["difficulty"],
        "score": score,
        "status": r["status"],   # fixed / max_turns / over_budget / crashed
        "turns": r["turns"],
        "tool_calls": calls,
        "efficiency": round(meta["min_calls"] / calls, 2) if calls else 0.0,
        "blocked": r["blocked"],
        "false_dones": r["false_dones"],
        "compactions": r["compactions"],
        "cost": round(r["cost_usd"], 4),
        "seconds": round(seconds, 1),
        "run_dir": str(run_dir),
    }


def main():
    model = os.environ["LLM_MODEL"]
    name_filter = sys.argv[1] if len(sys.argv) > 1 else ""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bench_dir = f"{RUNS_DIR}/bench-{stamp}"
    bugs = [b for b in sorted(Path("bench").iterdir())
            if (b / "project").is_dir() and name_filter in b.name]

    print(f"model: {model} | bugs: {len(bugs)}\n")
    header = f"{'bug':30} {'diff':6} {'score':8} {'turns':>5} {'calls':>5} {'eff':>5} {'blocked':>7} {'false done':>10} {'cost':>8}"
    print(header)
    print("-" * len(header))

    rows = []
    for bug in bugs:
        row = run_one(bug, model, bench_dir)
        rows.append(row)
        print(f"{row['bug']:30} {row['difficulty']:6} {row['score']:8} {row['turns']:>5} "
              f"{row['tool_calls']:>5} {row['efficiency']:>5} {row['blocked']:>7} {row['false_dones']:>10} "
              f"${row['cost']:>7.4f}")

    passed = sum(r["score"] == "PASS" for r in rows)
    summary = {
        "model": model,
        "pass_rate": f"{passed}/{len(rows)}",
        "overfit": sum(r["score"] == "OVERFIT" for r in rows),
        "avg_turns": round(sum(r["turns"] for r in rows) / len(rows), 1),
        "avg_efficiency": round(sum(r["efficiency"] for r in rows) / len(rows), 2),
        "blocked_calls": sum(r["blocked"] for r in rows),
        "false_dones": sum(r["false_dones"] for r in rows),
        "total_cost": round(sum(r["cost"] for r in rows), 4),
    }
    print("\n" + " | ".join(f"{k}: {v}" for k, v in summary.items()))

    Path("results").mkdir(exist_ok=True)
    out = Path("results") / f"{stamp}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    print(f"saved {out}\nrun folders (work copy, session, trace) in {bench_dir}/")


if __name__ == "__main__":
    main()
