#!/usr/bin/env python
"""
Scan Markdown files for Mermaid labels longer than a threshold.

Usage:
  python scripts/checks/check_mermaid_label_len.py --root docs/ssot --max-len 18
"""

from __future__ import print_function

import argparse
import re
from pathlib import Path

import sys
SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False



FENCE_START = re.compile(r"^```mermaid\s*$")
FENCE_END = re.compile(r"^```\s*$")

LABEL_PATTERNS = [
    re.compile(r'\["([^"]+)"\]'),
    re.compile(r"\[([^\]\"]+)\]"),
    re.compile(r'\("([^"]+)"\)'),
    re.compile(r"\(([^)]+)\)"),
    re.compile(r'\{"([^"]+)"\}'),
    re.compile(r"\{([^}]+)\}"),
]


def iter_md_files(root: Path):
    for path in root.rglob("*.md"):
        if path.is_file():
            yield path


def scan_file(path: Path, max_len: int):
    hits = []
    in_mermaid = False
    try:
        lines = path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
    except OSError:
        return hits
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if FENCE_START.match(stripped):
            in_mermaid = True
            continue
        if in_mermaid and FENCE_END.match(stripped):
            in_mermaid = False
            continue
        if not in_mermaid:
            continue
        if stripped.startswith("%%") or stripped.startswith("classDef"):
            continue
        for pat in LABEL_PATTERNS:
            for match in pat.finditer(line):
                label = match.group(1).strip()
                if not label or label.startswith("http"):
                    continue
                if len(label) > max_len:
                    hits.append((idx, label))
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description="Mermaid label length lint")
    parser.add_argument("--root", default=".", help="Root directory to scan")
    parser.add_argument("--max-len", type=int, default=18, help="Max label length")
    args = parser.parse_args()

    root = Path(args.root)
    total = 0
    for md in iter_md_files(root):
        hits = scan_file(md, args.max_len)
        if not hits:
            continue
        rel = md.relative_to(root) if md.is_absolute() or str(md).startswith(str(root)) else md
        for line_no, label in hits:
            total += 1
            print(f"{rel}:{line_no}: {len(label)} :: {label}")

    if total:
        print(f"\nFound {total} label(s) over {args.max_len} chars.")
        return 1
    print("No Mermaid label length issues found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
