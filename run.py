"""Run the agent on one project, or resume a stopped run.

    python run.py examples/bug01_off_by_one
    python run.py examples/bug01_off_by_one --max-cost 0.05
    python run.py --resume runs/20261130-230000_bug01_off_by_one --max-cost 0.25
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from greenbar.approve import apply_changes, changed_files, is_protected
from greenbar.config import MAX_COST_USD, MAX_TURNS, RUNS_DIR
from greenbar.loop import resume_agent, run_agent
from greenbar.trace import Tracer

parser = argparse.ArgumentParser()
parser.add_argument("project", nargs="?", help="project folder with failing tests")
parser.add_argument("--resume", metavar="RUN_DIR", help="continue a saved run")
parser.add_argument("--max-cost", type=float, default=MAX_COST_USD, help="dollar cap (total)")
parser.add_argument("--max-turns", type=int, default=MAX_TURNS, help="turn cap (total)")
args = parser.parse_args()
limits = {"max_turns": args.max_turns, "max_cost_usd": args.max_cost}

if args.resume:
    run_dir = Path(args.resume)
    print(f"resuming {run_dir}\n")
    result = resume_agent(str(run_dir / "session.json"),
                          trace_path=str(run_dir / "trace.jsonl"), **limits)
elif args.project:
    run_dir = Path(RUNS_DIR) / f"{time.strftime('%Y%m%d-%H%M%S')}_{Path(args.project).name}"
    shutil.copytree(args.project, run_dir / "work")
    (run_dir / "source.txt").write_text(args.project)
    print(f"working on a copy: {run_dir / 'work'}\n")
    result = run_agent(str(run_dir / "work"), "The tests in this project are failing. Fix them.",
                       os.environ["LLM_MODEL"], session_path=str(run_dir / "session.json"),
                       trace_path=str(run_dir / "trace.jsonl"), **limits)
else:
    parser.error("give a project folder or --resume RUN_DIR")

print(f"\n=== status: {result['status']} | turns: {result['turns']} "
      f"| blocked: {result['blocked']} | false done: {result['false_dones']} "
      f"| compactions: {result['compactions']} | cost: ${result['cost_usd']:.4f} ===")
print(result["message"])
if result["status"] in ("over_budget", "max_turns"):
    print(f"\nto keep going: python run.py --resume {run_dir} --max-cost <higher>")
print(f"\nrun folder: {run_dir}   (timeline: python show_trace.py)")

source = (run_dir / "source.txt").read_text()
work = str(run_dir / "work")
print("\n=== diff (original vs copy) ===")
subprocess.run(["diff", "-ru", "-x", "__pycache__", "-x", ".pytest_cache", source, work])

# Approval: nothing touches the original project unless a human says yes.
files = changed_files(source, work)
if result["status"] != "fixed" or not files:
    sys.exit(0)
print(f"\nchanged files: {', '.join(files)}")
if is_protected(source):
    decision = "skipped: benchmark fixture"
    print("not applying: this project is a benchmark fixture (its bug must stay)")
elif not sys.stdin.isatty():
    decision = "skipped: no one to ask"
    print("not applying: no terminal to ask for approval")
else:
    answer = input(f"Apply these changes to {source}? [y/N] ").strip().lower()
    decision = "approved" if answer == "y" else "rejected"
    if decision == "approved":
        apply_changes(source, work, files)
        print(f"applied {len(files)} file(s) to {source}")
    else:
        print("not applied: the original is unchanged")
Tracer(str(run_dir / "trace.jsonl")).log("approval", decision=decision, files=files)
