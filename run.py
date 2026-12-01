import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from greenbar.config import TRACE_DIR
from greenbar.loop import run_agent

if len(sys.argv) != 2:
    sys.exit("usage: python run.py <project_folder>")

source = sys.argv[1]
work = tempfile.mkdtemp(prefix="greenbar_")
shutil.copytree(source, work, dirs_exist_ok=True)
trace = f"{TRACE_DIR}/{time.strftime('%Y%m%d-%H%M%S')}_{Path(source).name}.jsonl"
print(f"working on a copy: {work}\n")

result = run_agent(work, "The tests in this project are failing. Fix them.",
                   model=os.environ["LLM_MODEL"], trace_path=trace)
print(f"\n=== status: {result['status']} | turns: {result['turns']} "
      f"| blocked: {result['blocked']} | false done: {result['false_dones']} "
      f"| cost: ${result['cost_usd']:.4f} ===")
print(result["message"])
print(f"\ntrace: {trace}   (view it: python show_trace.py)")

print("\n=== diff (original vs copy) ===")
subprocess.run(["diff", "-ru", "-x", "__pycache__", "-x", ".pytest_cache", source, work])
