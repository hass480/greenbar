import filecmp
import shutil
from pathlib import Path

from greenbar.tools import SKIP_DIRS

PROTECTED = ("examples", "bench")   # benchmark fixtures: their bugs must stay broken


def changed_files(source: str, work: str) -> list[str]:
    """Files the agent changed: present in both folders with different contents."""
    changed = []
    for p in sorted(Path(work).rglob("*")):
        rel = p.relative_to(work)
        if not p.is_file() or any(part in SKIP_DIRS for part in rel.parts):
            continue
        original = Path(source) / rel
        if original.is_file() and not filecmp.cmp(p, original, shallow=False):
            changed.append(str(rel))
    return changed


def is_protected(source: str) -> bool:
    """True for folders inside this repo's examples/ or bench/."""
    root = Path(__file__).resolve().parent.parent
    target = Path(source).resolve()
    return any(target.is_relative_to(root / name) for name in PROTECTED)


def apply_changes(source: str, work: str, files: list[str]) -> None:
    """Copy the approved files from the agent's copy back over the originals."""
    for rel in files:
        shutil.copy2(Path(work) / rel, Path(source) / rel)
