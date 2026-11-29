import os
import shutil
import subprocess
import sys
import tempfile

from greenbar.loop import run_agent

if len(sys.argv) != 2:
    sys.exit("usage: python run.py <project_folder>")

source = sys.argv[1]
work = tempfile.mkdtemp(prefix="greenbar_")
shutil.copytree(source, work, dirs_exist_ok=True)
print(f"working on a copy: {work}\n")

answer = run_agent(work, "The tests in this project are failing. Fix them.",
                   model=os.environ["LLM_MODEL"])
print("\n=== Claude says ===\n" + answer)

print("\n=== diff (original vs copy) ===")
subprocess.run(["diff", "-ru", "-x", "__pycache__", "-x", ".pytest_cache", source, work])
