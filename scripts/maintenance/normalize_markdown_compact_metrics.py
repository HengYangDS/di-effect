"""Normalize compact markdown metric lines into bullet lists."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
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
    check: bool = typer.Option(False, '--check', help='Check only; no files are modified.'),
    min_labels: int = typer.Option(
        MIN_DEFAULT_LABELS,
        '--min-labels',
        help='Minimum metric label count on a line before normalization.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize compact metric lines in markdown files."""
    args = SimpleNamespace(
        check=check,
        min_labels=min_labels,
        paths=paths,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    if args.min_labels < 2:
        raise typer.BadParameter('min-labels must be >= 2.')
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Run normalization across target markdown files."""
    root = repo_root()
    candidates = resolve_doc_paths(root, paths=args.paths or [root], repo_root=root)
    if not candidates:
        emit_line('No markdown files to normalize.')
        return 0

    changed_files = 0
    rewritten_lines = 0
    for path in candidates:
        try:
            text = read_text(path, encoding='utf-8-sig', errors='replace')
        except OSError:
            continue
        lines = text.splitlines()
        normalized, changed, line_count = _normalize_lines(lines, min_labels=args.min_labels)
        if not changed:
            continue
        changed_files += 1
        rewritten_lines += line_count
        rel = path.relative_to(root)
        emit_line(f'{rel}: normalized {line_count} compact metric line(s)')
        if not args.check:
            body = '\n'.join(normalized).rstrip('\n')
            write_text(path, body + '\n', encoding='utf-8', newline='\n')

    if changed_files == 0:
        emit_line('No compact metric lines detected.')
        return 0

    emit_line(f'Files changed: {changed_files}; lines normalized: {rewritten_lines}')
    if args.check:
        return 1
    return 0


def _normalize_lines(lines: List[str], *, min_labels: int) -> Tuple[List[str], bool, int]:
    """Normalize compact metric lines and return updated lines with change stats."""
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

        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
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


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> Tuple[Optional[str], int, bool]:
    """Return updated fenced-block state."""
    match = FENCE_RE.match(line)
    if not match:
        return fence, fence_len, False
    fence_chars = match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _rewrite_compact_metric_line(line: str, *, min_labels: int) -> Optional[List[str]]:
    """Rewrite a compact metric line into a bullet list when needed."""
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

    indent = re.match(r'^(\s*)', line).group(1)
    return [f'{indent}- {segment}' for segment in segments]


def _split_metric_segments(stripped: str, matches: List[Match[str]]) -> List[str]:
    """Split one compact line into metric segments."""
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


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
