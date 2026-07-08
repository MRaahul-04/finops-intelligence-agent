"""Check whether the repository is clean enough to ZIP/share."""

from __future__ import annotations

from pathlib import Path


def project_root() -> Path:
    current = Path.cwd().resolve()
    if (current / "backend" / "app").exists():
        return current
    if current.name == "backend" and (current / "app").exists():
        return current.parent
    return Path(__file__).resolve().parents[1]


def main() -> None:
    root = project_root()
    forbidden_names = {"__pycache__", ".pytest_cache", ".pytest_tmp", ".mypy_cache", ".ruff_cache"}
    forbidden_files = {"backend/.env", "frontend/.env.local", "frontend/tsconfig.tsbuildinfo", "backend/data/finops.db"}
    forbidden_dirs = {
        ".venv",
        "backend/.venv",
        ".idea",
        ".tmp",
        "backend/.tmp",
        "backend/.pytest_tmp",
        "frontend/node_modules",
        "frontend/.next",
    }

    problems: list[str] = []
    for relative in forbidden_dirs | forbidden_files:
        if (root / relative).exists():
            problems.append(relative)

    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if path.name.startswith("pytest-cache-files-"):
            problems.append(rel)
        elif path.name in forbidden_names or path.suffix in {".pyc", ".pyo"}:
            problems.append(rel)

    if problems:
        joined = "\n - ".join(sorted(set(problems)))
        raise SystemExit(f"Package hygiene failed. Remove:\n - {joined}")

    print("Package hygiene OK")


if __name__ == "__main__":
    main()
