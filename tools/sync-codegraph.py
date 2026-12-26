#!/usr/bin/env python3
"""Sync CodeGraph's JS projection of the inline game script.

index.html remains the source of truth. The projection preserves line numbers
and must never be edited directly. No application or signing files are read.
"""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "index.html"
PROJECTION = ROOT / "codegraph-source" / "index-script.js"


def main() -> None:
    html = SOURCE.read_text(encoding="utf-8")
    scripts = list(re.finditer(r"<script\b[^>]*>([\s\S]*?)</script\s*>", html, re.IGNORECASE))
    if len(scripts) != 1:
        raise SystemExit(f"Expected exactly one inline <script>, found {len(scripts)}; projection unchanged")
    script = scripts[0]
    line_padding = html[:script.start(1)].count("\n")
    header = "/* GENERATED from ../index.html; edit index.html, not this file. Lines match the source HTML. */"
    projection = header + "\n" * line_padding + script.group(1)
    PROJECTION.parent.mkdir(parents=True, exist_ok=True)
    old = PROJECTION.read_text(encoding="utf-8") if PROJECTION.exists() else None
    if old != projection:
        temp_name = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=PROJECTION.parent,
                                             prefix=".index-script-", suffix=".tmp", delete=False) as temp:
                temp_name = temp.name
                temp.write(projection)
            os.replace(temp_name, PROJECTION)
        finally:
            if temp_name and os.path.exists(temp_name):
                os.unlink(temp_name)
        print(f"Updated {PROJECTION.relative_to(ROOT)} (line numbers match index.html)", flush=True)
    else:
        print("JS projection is already current", flush=True)
    if not (ROOT / ".codegraph").is_dir():
        raise SystemExit("No .codegraph directory; run codegraph init --local-only --yes first")
    env = os.environ.copy()
    env["CODEGRAPH_TELEMETRY"] = "0"
    env["DO_NOT_TRACK"] = "1"
    for attempt in range(4):
        try:
            result = subprocess.run(["codegraph", "sync", str(ROOT)], cwd=ROOT, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        except FileNotFoundError:
            raise SystemExit("codegraph executable not found on PATH") from None
        if result.stdout:
            print(result.stdout, end="", flush=True)
        if result.returncode == 0:
            return
        if attempt < 3 and ("locked" in result.stdout.lower() or "file lock" in result.stdout.lower()):
            print("CodeGraph is busy; retrying…", flush=True)
            time.sleep(1)
            continue
        raise SystemExit(f"codegraph sync failed with exit status {result.returncode}")


if __name__ == "__main__":
    main()
