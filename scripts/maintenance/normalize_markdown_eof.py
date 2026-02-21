"""Normalize trailing blank lines in Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import argparse
from pathlib import Path

# ============================================================================
# Config
# ============================================================================

ROOT = Path(__file__).resolve().parents[2]

EXCLUDE_DIRS = {
    '.git',
    '.venv',
    'venv',
    'node_modules',
    'dist',
    'build',
    '.tox',
    'var',
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_markdown_files() -> list[Path]:
    paths: list[Path] = []
    for path in ROOT.rglob('*.md'):
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        paths.append(path)
    return paths


def _normalize(text: str) -> str:
    lines = text.splitlines()
    while lines and lines[-1] == '':
        lines.pop()
    if not lines:
        return ''
    return '\n'.join(lines) + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Normalize trailing blank lines in markdown files.'
    )
    parser.add_argument('--check', action='store_true', help='Check only; no files are modified.')
    args = parser.parse_args()

    changed = []
    for path in _iter_markdown_files():
        text = path.read_text(encoding='utf-8')
        normalized = _normalize(text)
        if normalized != text:
            changed.append(path)
            if not args.check:
                path.write_text(normalized, encoding='utf-8')

    if changed:
        for path in changed:
            print(f'Needs EOF cleanup: {path.relative_to(ROOT)}')
        return 1 if args.check else 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
