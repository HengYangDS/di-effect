"""Normalize thematic breaks in Markdown files."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.docs.normalize.markdown.fences import update_fence_state
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Bootstrap
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Types and Constants
# ============================================================================

EXCLUDE_ROOTS = set(DEFAULT_SKIP_ROOTS)
EXCLUDE_PARTS = set(DEFAULT_SKIP_PARTS)
THEMATIC_BREAK_MARKERS = {'*', '-', '_', '='}
MIN_BREAK_LEN = 3
CANONICAL_THEMATIC_BREAK = '---'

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
    check: bool = check_option(help_text='Check only; no files are modified.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize thematic breaks for the requested markdown files."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_markdown_files(paths: List[Path]) -> List[Path]:
    return resolve_doc_paths(
        ROOT,
        paths=paths or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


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


def _is_h2_heading(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith('## ')


def _normalize_content_line(
    line: str,
    *,
    seen_first_h2: bool,
    prev_non_empty_break: bool,
) -> Tuple[List[str], bool, bool, bool]:
    updated_lines: List[str] = []
    changed = False
    if _is_h2_heading(line):
        if seen_first_h2 and not prev_non_empty_break:
            leading_ws = line[: len(line) - len(line.lstrip())]
            updated_lines.append(f'{leading_ws}{CANONICAL_THEMATIC_BREAK}')
            updated_lines.append('')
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
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            normalized.append(line)
            continue
        if (
            _is_h2_heading(line)
            and seen_first_h2
            and prev_non_empty_break
            and normalized
            and normalized[-1].strip()
        ):
            normalized.append('')
            changed = True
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


def _run(args: DynamicValue) -> int:
    changed: List[Path] = []
    for path in _iter_markdown_files(args.paths):
        text = read_text(path, encoding='utf-8')
        normalized, updated = _normalize(text)
        if updated and normalized != text:
            changed.append(path)
            if not args.check:
                write_text_path(path, normalized, encoding='utf-8', newline='\n')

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

main = typer_app_main(app)
