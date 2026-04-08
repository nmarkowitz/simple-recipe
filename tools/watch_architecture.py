#!/usr/bin/env python3
"""Watch the repository and refresh ARCHITECTURE.md after file changes."""

from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

IGNORE_PARTS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
    ".codex",
}

WATCH_SUFFIXES = {".py", ".md", ".txt", ".toml", ".yaml", ".yml", ".json"}


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def iter_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in IGNORE_PARTS for part in path.parts):
            continue
        if path.suffix in WATCH_SUFFIXES or path.name in {"AGENTS.md", "ARCHITECTURE.md"}:
            paths.append(path)
    return sorted(paths)


def snapshot(root: Path) -> str:
    digest = hashlib.sha256()
    for path in iter_paths(root):
        rel = path.relative_to(root).as_posix()
        stat = path.stat()
        digest.update(rel.encode("utf-8"))
        digest.update(str(stat.st_mtime_ns).encode("utf-8"))
        digest.update(str(stat.st_size).encode("utf-8"))
    return digest.hexdigest()


def run_sync(root: Path) -> None:
    subprocess.run(
        [sys.executable, str(root / "tools" / "sync_architecture.py")],
        cwd=root,
        check=True,
    )
    print("Refreshed ARCHITECTURE.md")


def main() -> None:
    root = repo_root()
    run_sync(root)
    previous = snapshot(root)
    print(f"Watching {root} for architecture-impacting changes...")
    while True:
        time.sleep(1.0)
        current = snapshot(root)
        if current == previous:
            continue
        previous = current
        run_sync(root)


if __name__ == "__main__":
    main()
