"""Normalize thematic breaks in Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._text_io import read_text
from scripts._shared._text_io import write_text
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT = SCRIPT_ROOT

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

THEMATIC_BREAK_MARKERS = {'*', '-', '_', '='}
MIN_BREAK_LEN = 3
CANONICAL_THEMATIC_BREAK = '---'
FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Normalize thematic breaks in markdown files.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to repo scan).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check only; no files are modified.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    args = SimpleNamespace(check=check, paths=paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _iter_markdown_files(paths: List[Path]) -> List[Path]:
    if paths:
        return _expand_paths(paths)
    paths: List[Path] = []
    for path in ROOT.rglob('*.md'):
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        paths.append(path)
    return paths


def _expand_paths(paths: List[Path]) -> List[Path]:
    expanded: List[Path] = []
    seen = set()
    for path in paths:
        resolved = path if path.is_absolute() else (ROOT / path).resolve()
        if resolved.is_dir():
            for md_path in resolved.rglob('*.md'):
                if _is_excluded(md_path):
                    continue
                if md_path not in seen:
                    seen.add(md_path)
                    expanded.append(md_path)
            continue
        if resolved.suffix.lower() != '.md':
            continue
        if _is_excluded(resolved):
            continue
        if resolved not in seen:
            seen.add(resolved)
            expanded.append(resolved)
    return expanded


def _is_excluded(path: Path) -> bool:
    try:
        rel = path.relative_to(ROOT)
    except ValueError:
        return False
    return any(part in EXCLUDE_DIRS for part in rel.parts)


def _normalize_line(line: str) -> Tuple[str, bool, bool]:
    stripped = line.strip()
    if not stripped:
        return line, False, False
    condensed = ''.join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < MIN_BREAK_LEN:
        return line, False, False
    marker = condensed[0]
    if marker not in THEMATIC_BREAK_MARKERS:
        return line, False, False
    if any(ch != marker for ch in condensed):
        return line, False, False
    leading_ws = line[: len(line) - len(line.lstrip())]
    normalized = f'{leading_ws}{CANONICAL_THEMATIC_BREAK}'
    if normalized == line:
        return line, False, True
    return normalized, True, True


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> Tuple[Optional[str], int, bool]:
    fence_match = FENCE_RE.match(line)
    if not fence_match:
        return fence, fence_len, False
    fence_chars = fence_match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _normalize(text: str) -> Tuple[str, bool]:
    lines = text.splitlines()
    changed = False
    normalized: List[str] = []
    in_frontmatter = False
    fence = None
    fence_len = 0
    last_break = False
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if idx == 0 and stripped == '---':
            in_frontmatter = True
            normalized.append(line)
            last_break = False
            continue
        if in_frontmatter:
            normalized.append(line)
            if stripped == '---':
                in_frontmatter = False
            last_break = False
            continue
        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence:
            normalized.append(line)
            last_break = False
            continue
        updated, updated_flag, is_break = _normalize_line(line)
        if is_break:
            if last_break:
                changed = True
                continue
            last_break = True
        elif stripped:
            last_break = False
        normalized.append(updated)
        changed = changed or updated_flag
    if not changed:
        return text, False
    suffix = '\n' if text.endswith('\n') else ''
    return '\n'.join(normalized) + suffix, True


def _run(args: SimpleNamespace) -> int:
    changed: List[Path] = []
    for path in _iter_markdown_files(args.paths):
        text = read_text(path, encoding='utf-8')
        normalized, updated = _normalize(text)
        if updated and normalized != text:
            changed.append(path)
            if not args.check:
                write_text(path, normalized, encoding='utf-8', newline='\n')

    if changed:
        if args.check:
            for path in changed:
                print(f'Needs thematic break normalization: {path.relative_to(ROOT)}')
            return 1
        for path in changed:
            print(f'Normalized thematic breaks: {path.relative_to(ROOT)}')
        return 0
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
