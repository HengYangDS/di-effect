"""Normalize compact markdown metric lines into bullet lists."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Types and Constants
# ============================================================================

METRIC_LABEL_RE = re.compile(r'\*\*[^*\n]+\*\*:\s+\S')
LIST_ITEM_RE = re.compile(r'^(?:[-*+]\s+|\d+\.\s+)')
SKIP_PREFIXES = ('#', '>', '|')
MIN_DEFAULT_LABELS = 3

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to normalize.',
)

app = typer.Typer(
    help='Normalize compact markdown metric lines into bullet lists.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = check_option(help_text='Check only; no files are modified.'),
    min_labels: int = typer.Option(
        MIN_DEFAULT_LABELS,
        '--min-labels',
        help='Minimum metric label count on a line before normalization.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize compact metric lines in markdown files."""
    return run_local_prepared_command(
        locals(),
        post_prepare=_prepare_run_args,
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_run_args(args: DynamicValue) -> None:
    if args.min_labels < 2:  # noqa: PLR2004
        raise typer.BadParameter('min-labels must be >= 2.')


def _prepare_run_args(args: DynamicValue) -> object:
    _validate_run_args(args)
    return apply_scoped_target_paths(args)


def _run(args: DynamicValue) -> int:
    root = repo_root()
    candidates = resolve_doc_paths(root, paths=args.paths or [root], repo_root=root)
    if not candidates:
        emit_line('No markdown files to normalize.')
        return 0

    changed_files = 0
    rewritten_lines = 0
    for path in candidates:
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        normalized, changed, line_count = _normalize_lines(lines, min_labels=args.min_labels)
        if not changed:
            continue
        changed_files += 1
        rewritten_lines += line_count
        rel = path.relative_to(root)
        emit_line(f'{rel}: normalized {line_count} compact metric line(s)')
        if not args.check:
            body = '\n'.join(normalized).rstrip('\n')
            write_text_path(path, body + '\n', encoding='utf-8', newline='\n')

    if changed_files == 0:
        emit_line('No compact metric lines detected.')
        return 0

    emit_line(f'Files changed: {changed_files}; lines normalized: {rewritten_lines}')
    if args.check:
        return 1
    return 0


def _normalize_lines(lines: List[str], *, min_labels: int) -> Tuple[List[str], bool, int]:
    normalized: List[str] = []
    changed = False
    rewrites = 0
    fence = None
    fence_len = 0
    in_frontmatter = False

    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()

        if line_no == 1 and stripped == '---':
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

        rewritten = _rewrite_compact_metric_line(line, min_labels=min_labels)
        if rewritten is None:
            normalized.append(line)
            continue
        normalized.extend(rewritten)
        changed = True
        rewrites += 1
    return normalized, changed, rewrites


def _rewrite_compact_metric_line(line: str, *, min_labels: int) -> Optional[List[str]]:
    stripped = line.strip()
    if not stripped:
        return None
    if stripped.startswith(SKIP_PREFIXES):
        return None
    if LIST_ITEM_RE.match(stripped):
        return None
    if '|' in stripped:
        return None

    matches = list(METRIC_LABEL_RE.finditer(stripped))
    if len(matches) < min_labels:
        return None

    segments = _split_metric_segments(stripped, matches)
    if len(segments) < min_labels:
        return None

    indent_match = re.match(r'^(\s*)', line)
    indent = indent_match.group(1) if indent_match else ''
    return [f'{indent}- {segment}' for segment in segments]


def _split_metric_segments(stripped: str, matches: List[Match[str]]) -> List[str]:
    segments: List[str] = []
    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(stripped)
        segment = stripped[start:end].strip()
        if segment:
            segments.append(segment)
    return segments


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
