"""Operational readiness check for Sprint 1.

Runs the required local verification gates in one command:
- Python compile check
- pytest suite
- Sprint 1 API smoke verification

Run from either the project root or backend folder:
    python scripts/verify_operational.py
    python ../scripts/verify_operational.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def project_root() -> Path:
    current = Path.cwd().resolve()
    if (current / "backend" / "app").exists():
        return current
    if current.name == "backend" and (current / "app").exists():
        return current.parent
    return Path(__file__).resolve().parents[1]


def run(command: list[str], cwd: Path) -> None:
    print(f"$ {' '.join(command)}")
    subprocess.run(command, cwd=cwd, check=True)


def main() -> None:
    root = project_root()
    backend = root / "backend"

    os.environ.setdefault("FINOPS_ENABLE_CHROMA", "false")
    os.environ.setdefault("FINOPS_ENABLE_OPENAI_SCORING", "false")
    os.environ.setdefault("FINOPS_ENABLE_REDIS_QUEUE", "false")

    run([sys.executable, "-m", "compileall", "-q", "app", "tests"], cwd=backend)
    run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=backend)
    run([sys.executable, str(root / "scripts" / "verify_sprint1.py")], cwd=backend)

    print("Operational readiness OK")
    print("Sprint 1 is ready for manual API and optional Docker checks.")


if __name__ == "__main__":
    main()
