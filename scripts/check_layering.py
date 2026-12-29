#!/usr/bin/env python3
"""Enforce Forge 10-package acyclic layering DAG, file-line cap (<800 lines), and standalone imports."""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MAX_LINES = 800

LAYER_RANK: dict[str, int] = {
    "core": 0,
    "i18n": 1,
    "platform": 2,
    "text": 3,
    "syntax": 4,
    "search": 5,
    "tools": 6,
    "render": 7,
    "editor": 8,
    "app": 9,
    "root": 10,
    "tests": 11,
}

IMPORT_RE = re.compile(r'^(?:[A-Za-z_][A-Za-z0-9_]*\s+)?#"?forge/([A-Za-z0-9_/]+)"?\s*$', re.MULTILINE)
XUOS_IMPORT_RE = re.compile(r'#"?xuos/', re.MULTILINE)


def package_of(rel: Path) -> str:
    parts = rel.parts
    if len(parts) == 1:
        return "root"
    return parts[0]


def main() -> int:
    errors: list[str] = []
    xu_files = sorted(
        p for p in ROOT.rglob("*.xu")
        if p.is_file() and p.relative_to(ROOT).parts[0] not in {".git", "build"}
    )
    if not xu_files:
        print("ERROR: no .xu source files found", file=sys.stderr)
        return 1

    edge_count = 0
    for path in xu_files:
        rel = path.relative_to(ROOT)
        pkg = package_of(rel)
        if pkg not in LAYER_RANK:
            errors.append(f"{rel}: unknown package directory {pkg!r}")
            continue
        text = path.read_text(encoding="utf-8")
        line_count = len(text.splitlines())
        if line_count >= MAX_LINES:
            errors.append(f"{rel}: {line_count} lines exceeds modular cap (< {MAX_LINES} lines)")
        if XUOS_IMPORT_RE.search(text):
            errors.append(f"{rel}: forbidden direct #xuos/* import found")
        src_rank = LAYER_RANK[pkg]
        for match in IMPORT_RE.finditer(text):
            target = match.group(1)
            edge_count += 1
            if target not in LAYER_RANK:
                errors.append(f"{rel}: imports unknown internal package forge/{target}")
                continue
            dst_rank = LAYER_RANK[target]
            if dst_rank >= src_rank and pkg != target:
                errors.append(
                    f"{rel}: layering violation ({pkg} [rank {src_rank}] imports forge/{target} [rank {dst_rank}])"
                )
            elif pkg == target:
                errors.append(f"{rel}: redundant self-package import forge/{target}")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"PASS: layering DAG clean ({len(xu_files)} .xu files, {edge_count} internal edges, all < {MAX_LINES} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
