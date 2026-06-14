from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "skills"
TARGETS = [ROOT / ".cursor" / "skills", ROOT / ".agents" / "skills"]


def _on_rm_error(func, path, exc_info) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _replace_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst, onexc=_on_rm_error)
    shutil.copytree(src, dst)


def sync() -> None:
    if not SOURCE.is_dir():
        raise SystemExit(f"Missing source directory: {SOURCE}")

    for target in TARGETS:
        target.parent.mkdir(parents=True, exist_ok=True)
        _replace_tree(SOURCE, target)
        print(f"Synced {SOURCE.relative_to(ROOT)}/ -> {target.relative_to(ROOT)}/")


if __name__ == "__main__":
    sync()
