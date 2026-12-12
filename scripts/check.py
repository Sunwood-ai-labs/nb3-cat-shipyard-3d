#!/usr/bin/env python3
"""Run the repository's lightweight README and Python checks locally and in CI."""

import ast
import json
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


def check_origami() -> None:
    """Check inputs and the committed Pages payload without rebuilding it."""
    source = ROOT / "assets/origami/source"
    prompts = ROOT / "prompts/origami"
    data = ROOT / "docs/data/origami"
    night_textures = ("night_color.jpg", "night_background.jpg")
    source_textures = ("color.jpg", "depth.png", "normals.jpg", "background.jpg", "background-depth.png")
    for name in source_textures + night_textures:
        path = source / name
        if path.stat().st_size == 0:
            raise ValueError(f"{path.relative_to(ROOT)} is empty")
    json.loads((source / "scene.json").read_text(encoding="utf-8"))
    for name in ("README.md", "1-image.md", "2-depth.md", "3-normals.md", "4-background.md", "5-night.md"):
        path = prompts / name
        if not path.read_text(encoding="utf-8").strip():
            raise ValueError(f"{path.relative_to(ROOT)} is empty")

    manifest = json.loads((data / "scene.json").read_text(encoding="utf-8"))
    if manifest["night_textures"] is not True:
        raise ValueError("docs/data/origami/scene.json: night textures must be enabled")
    payload_bytes = 0
    for name in ("color.jpg", "normals.jpg", "background.jpg", "doorway.jpg") + night_textures:
        path = data / name
        size = path.stat().st_size
        if size == 0:
            raise ValueError(f"{path.relative_to(ROOT)} is empty")
        payload_bytes += size
    for part in ("static", "boat", "fill", "objects", "background"):
        counts = manifest["parts"][part]
        expected_sizes = {
            "position": counts["vertices"] * 3 * 4,
            "uv": counts["vertices"] * 2 * 4,
            "index": counts["triangles"] * 3 * 4,
        }
        for kind, expected in expected_sizes.items():
            path = data / f"{part}-{kind}.bin"
            size = path.stat().st_size
            if size != expected:
                raise ValueError(f"{path.relative_to(ROOT)}: expected {expected} bytes, found {size}")
            payload_bytes += size
    if payload_bytes != manifest["bytes"]:
        raise ValueError("docs/data/origami/scene.json: download size does not match payload")
    print(f"Origami inputs and Pages payload passed ({payload_bytes:,} bytes)")


def main() -> int:
    check_origami()
    for relative_path in PYTHON_FILES:
        path = ROOT / relative_path
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    print("Python syntax checks passed: " + ", ".join(PYTHON_FILES))

    command = [sys.executable, str(ROOT / "scripts/lint_readme_polish.py"), "--repo", str(ROOT), "--require-demo"]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, SyntaxError, ValueError, KeyError, TypeError) as error:
        print(f"Check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
