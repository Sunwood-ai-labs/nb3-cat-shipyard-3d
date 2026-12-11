#!/usr/bin/env python3
"""Run the repository's lightweight README and Python checks locally and in CI."""

import ast
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PYTHON_FILES = (
    "scripts/check.py",
    "scripts/lint_readme_polish.py",
    "tools/build.py",
    "tools/record.py",
    "skills/nano-banana-3d-diorama/scripts/generate.py",
)


def main() -> int:
    for relative_path in PYTHON_FILES:
        path = ROOT / relative_path
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    print("Python syntax checks passed: " + ", ".join(PYTHON_FILES))

    command = [sys.executable, str(ROOT / "scripts/lint_readme_polish.py"), "--repo", str(ROOT), "--require-demo"]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, SyntaxError) as error:
        print(f"Check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
