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

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import resolve_doc_paths

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT = SCRIPT_ROOT

EXCLUDE_ROOTS = DEFAULT_SKIP_ROOTS
EXCLUDE_PARTS = DEFAULT_SKIP_PARTS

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
    """Normalize thematic breaks for the requested markdown files.

    Args:
        ctx: Typer context.
        check: When True, validate files without writing changes.
        config_path: Optional configuration file path.
        config_section: Optional configuration section name.
        log_json: When True, emit log output as JSON.
        paths: Files or directories to process.

    Returns:
        Process exit code, where 0 is success.
    """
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
    """Resolve markdown files from the provided paths.

    Args:
        paths: User-supplied file or directory paths.

    Returns:
        List of markdown file paths to process.
    """
    return resolve_doc_paths(
        ROOT,
        paths=paths or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


def _normalize_line(line: str) -> Tuple[str, bool, bool]:
    """Normalize a single line if it is a thematic break.

    Args:
        line: Line to inspect.

    Returns:
        Tuple of normalized line, changed flag, and thematic break flag.
    """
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
    """Track fenced code block state.

    Args:
        line: Current line being scanned.
        fence: Active fence marker character, if any.
        fence_len: Length of the opening fence marker.

    Returns:
        Updated fence marker, fence length, and a flag indicating a fence line.
    """
    fence_match = FENCE_RE.match(line)
    if not fence_match:
        return fence, fence_len, False
    fence_chars = fence_match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _is_h2_heading(line: str) -> bool:
    """Return True when the line is an H2 heading."""
    stripped = line.lstrip()
    return stripped.startswith('## ')


def _normalize_content_line(
    line: str,
    *,
    seen_first_h2: bool,
    prev_non_empty_break: bool,
) -> Tuple[List[str], bool, bool, bool]:
    """Normalize a content line and manage thematic break state.

    Args:
        line: Current line to normalize.
        seen_first_h2: Whether the first H2 has been encountered.
        prev_non_empty_break: Whether the previous non-empty line was a break.

    Returns:
        Tuple of updated lines, changed flag, updated H2 flag, and break flag.
    """
    updated_lines: List[str] = []
    changed = False
    if _is_h2_heading(line):
        if seen_first_h2 and not prev_non_empty_break:
            leading_ws = line[: len(line) - len(line.lstrip())]
            updated_lines.append(f'{leading_ws}{CANONICAL_THEMATIC_BREAK}')
            changed = True
            prev_non_empty_break = True
        seen_first_h2 = True
    updated, updated_flag, is_break = _normalize_line(line)
    if is_break:
        if prev_non_empty_break:
            return updated_lines, True, seen_first_h2, prev_non_empty_break
        prev_non_empty_break = True
    elif line.strip():
        prev_non_empty_break = False
    updated_lines.append(updated)
    return updated_lines, changed or updated_flag, seen_first_h2, prev_non_empty_break


def _normalize(text: str) -> Tuple[str, bool]:
    """Normalize thematic breaks in a markdown document.

    Args:
        text: Original markdown content.

    Returns:
        Tuple of normalized content and changed flag.
    """
    lines = text.splitlines()
    changed = False
    normalized: List[str] = []
    in_frontmatter = False
    fence = None
    fence_len = 0
    seen_first_h2 = False
    prev_non_empty_break = False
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
        updated_lines, updated, seen_first_h2, prev_non_empty_break = _normalize_content_line(
            line,
            seen_first_h2=seen_first_h2,
            prev_non_empty_break=prev_non_empty_break,
        )
        normalized.extend(updated_lines)
        changed = changed or updated
    if not changed:
        return text, False
    suffix = '\n' if text.endswith('\n') else ''
    return '\n'.join(normalized) + suffix, True


def _run(args: SimpleNamespace) -> int:
    """Execute thematic break normalization for the requested files.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Process exit code, where 0 is success.
    """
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
                emit_line(f'Needs thematic break normalization: {path.relative_to(ROOT)}')
            return 1
        for path in changed:
            emit_line(f'Normalized thematic breaks: {path.relative_to(ROOT)}')
        return 0
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the CLI entry point."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
