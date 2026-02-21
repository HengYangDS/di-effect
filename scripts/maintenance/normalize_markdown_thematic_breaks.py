"""Normalize thematic breaks in Markdown files."""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import argparse
import re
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

THEMATIC_BREAK_MARKERS = {'*', '-', '_'}
MIN_BREAK_LEN = 3
CANONICAL_THEMATIC_BREAK = '---'
FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')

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


def _normalize_line(line: str) -> tuple[str, bool]:
    stripped = line.strip()
    if not stripped:
        return line, False
    condensed = ''.join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < MIN_BREAK_LEN:
        return line, False
    marker = condensed[0]
    if marker not in THEMATIC_BREAK_MARKERS:
        return line, False
    if any(ch != marker for ch in condensed):
        return line, False
    leading_ws = line[: len(line) - len(line.lstrip())]
    normalized = f'{leading_ws}{CANONICAL_THEMATIC_BREAK}'
    if normalized == line:
        return line, False
    return normalized, True


def _update_fence_state(
    line: str,
    fence: str | None,
    fence_len: int,
) -> tuple[str | None, int, bool]:
    fence_match = FENCE_RE.match(line)
    if not fence_match:
        return fence, fence_len, False
    fence_chars = fence_match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _normalize(text: str) -> tuple[str, bool]:
    lines = text.splitlines()
    changed = False
    normalized: list[str] = []
    in_frontmatter = False
    fence = None
    fence_len = 0
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if idx == 0 and stripped == '---':
            in_frontmatter = True
            normalized.append(line)
            continue
        if in_frontmatter:
            normalized.append(line)
            if stripped == '---':
                in_frontmatter = False
            continue
        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            normalized.append(line)
            continue
        updated, updated_flag = _normalize_line(line)
        normalized.append(updated)
        changed = changed or updated_flag
    if not changed:
        return text, False
    suffix = '\n' if text.endswith('\n') else ''
    return '\n'.join(normalized) + suffix, True


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Normalize thematic breaks in markdown files to '---'.",
    )
    parser.add_argument('--check', action='store_true', help='Check only; no files are modified.')
    args = parser.parse_args()

    changed = []
    for path in _iter_markdown_files():
        text = path.read_text(encoding='utf-8')
        normalized, updated = _normalize(text)
        if updated and normalized != text:
            changed.append(path)
            if not args.check:
                path.write_text(normalized, encoding='utf-8')

    if changed:
        for path in changed:
            print(f'Needs thematic break normalization: {path.relative_to(ROOT)}')
        return 1 if args.check else 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
