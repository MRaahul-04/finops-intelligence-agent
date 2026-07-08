"""Remove generated files so the project is hackathon-package ready.

Usage:
    python scripts/cleanup_workspace.py --dry-run
    python scripts/cleanup_workspace.py --apply
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
from pathlib import Path


STATIC_CLEANUP_PATHS = [
    ".idea",
    ".tmp",
    ".venv",
    "backend/.tmp",
    "backend/.pytest_tmp",
    "backend/.venv",
    "backend/.env",
    "backend/data/finops.db",
    "frontend/.env.local",
    "frontend/tsconfig.tsbuildinfo",
    "frontend/.next",
    "frontend/node_modules",
]

STATIC_CLEANUP_GLOBS = [
    "backend/pytest-cache-files-*",
    "**/__pycache__",
    "**/*.pyc",
    "**/.pytest_cache",
]


def project_root() -> Path:
    current = Path.cwd().resolve()
    if (current / "backend" / "app").exists():
        return current
    if current.name == "backend" and (current / "app").exists():
        return current.parent
    return Path(__file__).resolve().parents[1]


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def collect_cleanup_targets(root: Path) -> list[Path]:
    static_targets: list[Path] = []

    for relative in STATIC_CLEANUP_PATHS:
        target = root / relative
        if target.exists():
            static_targets.append(target)

    static_resolved = {path.resolve() for path in static_targets}
    targets: list[Path] = list(static_targets)

    for pattern in STATIC_CLEANUP_GLOBS:
        for path in root.glob(pattern):
            if not path.exists():
                continue
            resolved = path.resolve()
            if any(parent in static_resolved for parent in resolved.parents):
                continue
            targets.append(path)

    unique_targets: list[Path] = []
    seen: set[Path] = set()
    for target in sorted({path.resolve() for path in targets}, key=lambda item: (len(item.parts), str(item))):
        if target in seen:
            continue
        if not _is_within(target, root):
            continue
        if any(parent in seen for parent in target.parents):
            continue
        seen.add(target)
        unique_targets.append(target)
    return unique_targets


def remove_target(path: Path) -> None:
    if path.is_dir():
        def handle_remove_readonly(func, target, exc_info):
            try:
                os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
                func(target)
            except Exception:
                raise exc_info[1]

        shutil.rmtree(path, onerror=handle_remove_readonly)
    else:
        path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean generated files from the FinOps workspace.")
    parser.add_argument("--apply", action="store_true", help="Actually delete files. Without this flag, dry-run only.")
    parser.add_argument("--dry-run", action="store_true", help="Print targets only (default behavior).")
    args = parser.parse_args()

    root = project_root()
    targets = collect_cleanup_targets(root)

    if not targets:
        print("No generated files found. Workspace already clean.")
        return

    print("Cleanup targets:")
    for target in targets:
        print(f" - {target.relative_to(root)}")

    should_apply = args.apply and not args.dry_run
    if not should_apply:
        print("Dry run complete. Re-run with --apply to delete these files/directories.")
        return

    for target in targets:
        remove_target(target)
    print("Cleanup complete.")


if __name__ == "__main__":
    main()
