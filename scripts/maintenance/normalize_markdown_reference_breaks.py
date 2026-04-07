"""Normalize reference line breaks in Markdown headers/footers and reference lists."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Match
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_ROOTS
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

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT = SCRIPT_ROOT

EXCLUDE_ROOTS = DEFAULT_SKIP_ROOTS
EXCLUDE_PARTS = DEFAULT_SKIP_PARTS

HEADER_LINE_LIMIT = 60
FOOTER_LINE_LIMIT = 60
MIN_REFERENCE_MATCHES = 2

FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
LIST_PREFIXES = ('- ', '* ', '+ ')
SKIP_PREFIXES = ('#', '>', '|')
REFERENCE_SENTENCE_RE = re.compile(r'(?:(?<=^)|(?<=\.\s))(\*\*?(?:For|See)\b)')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Normalize reference line breaks in markdown headers/footers and reference lists.',
    add_completion=False,
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to repo scan).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check only; no files are modified.'),
    header_lines: int = typer.Option(
        HEADER_LINE_LIMIT,
        '--header-lines',
        help='Header line window for reference guidance normalization.',
    ),
    footer_lines: int = typer.Option(
        FOOTER_LINE_LIMIT,
        '--footer-lines',
        help='Footer line window for reference guidance normalization.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize reference line breaks in markdown files."""
    args = SimpleNamespace(
        check=check,
        header_lines=header_lines,
        footer_lines=footer_lines,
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
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


@frozen
class _Paragraph:
    """Represent a paragraph with start/end indices and lines."""

    start: int
    end: int
    lines: Tuple[str, ...]


def _iter_markdown_files(paths: List[Path]) -> List[Path]:
    """Resolve markdown paths to normalize."""
    return resolve_doc_paths(
        ROOT,
        paths=paths or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


def _header_end(lines: List[str], limit: int) -> int:
    """Return the header scan end index."""
    for idx, line in enumerate(lines):
        if line.startswith('## '):
            return idx
    return min(len(lines) - 1, max(limit, 0))


def _footer_start(lines: List[str], limit: int) -> int:
    """Return the footer scan start index."""
    return max(len(lines) - max(limit, 0), 0)


def _update_fence_state(
    line: str, fence: Optional[str], fence_len: int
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


def _iter_paragraphs(lines: List[str]) -> Iterable[_Paragraph]:
    """Yield paragraphs outside of fenced code blocks."""
    fence = None
    fence_len = 0
    start = None
    for idx, line in enumerate(lines):
        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence:
            if start is not None:
                yield _Paragraph(start, idx - 1, tuple(lines[start:idx]))
                start = None
            continue
        if fence is not None:
            continue
        if not line.strip():
            if start is not None:
                yield _Paragraph(start, idx - 1, tuple(lines[start:idx]))
                start = None
            continue
        if start is None:
            start = idx
    if start is not None:
        yield _Paragraph(start, len(lines) - 1, tuple(lines[start:]))


def _is_list_item(line: str) -> bool:
    """Return True for markdown list items."""
    stripped = line.lstrip()
    return any(stripped.startswith(prefix) for prefix in LIST_PREFIXES)


def _is_skipped_block(line: str) -> bool:
    """Return True for blocks that should be skipped."""
    stripped = line.lstrip()
    return stripped.startswith(SKIP_PREFIXES)


def _strip_list_prefix(line: str) -> str:
    """Strip list bullet prefixes from a line."""
    stripped = line.lstrip()
    for prefix in LIST_PREFIXES:
        if stripped.startswith(prefix):
            return stripped[len(prefix) :]
    return stripped


def _reference_matches(text: str) -> List[Match[str]]:
    """Return regex matches for reference sentences."""
    return list(REFERENCE_SENTENCE_RE.finditer(text))


def _split_reference_paragraph(text: str, matches: List[Match[str]]) -> List[str]:
    """Split a reference paragraph into individual segments."""
    if not matches or matches[0].start() != 0:
        return []
    segments: List[str] = []
    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        segments.append(text[start:end].strip())
    return segments


def _rewrite_reference_paragraph(lines: Tuple[str, ...]) -> Optional[List[str]]:
    """Rewrite a reference paragraph into list items when needed."""
    stripped_first = lines[0].lstrip()
    if _is_list_item(stripped_first) or _is_skipped_block(stripped_first):
        return None
    text = ' '.join(line.strip() for line in lines)
    matches = _reference_matches(text)
    if len(matches) < MIN_REFERENCE_MATCHES:
        return None
    segments = _split_reference_paragraph(text, matches)
    if not segments:
        return None
    indent = re.match(r'^(\s*)', lines[0]).group(1)
    return [f'{indent}- {segment}' for segment in segments]


def _normalize_reference_list_items(
    lines: List[str],
    header_end: int,
    footer_start: int,
) -> Tuple[List[str], bool]:
    """Normalize wrapped reference list items."""
    updated = False
    new_lines: List[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        in_scope = idx <= header_end or idx >= footer_start
        if not in_scope or not _is_list_item(line):
            new_lines.append(line)
            idx += 1
            continue
        if line.rstrip().endswith('  '):
            new_lines.append(line)
            idx += 1
            continue
        if not _reference_matches(_strip_list_prefix(line)):
            new_lines.append(line)
            idx += 1
            continue
        merged = line.rstrip()
        cursor = idx + 1
        while cursor < len(lines):
            next_line = lines[cursor]
            if not next_line.strip():
                break
            if _is_list_item(next_line):
                break
            if next_line == next_line.lstrip():
                break
            merged = f'{merged} {next_line.strip()}'
            cursor += 1
            updated = True
        new_lines.append(merged)
        idx = cursor
    return new_lines, updated


def _normalize_text(
    text: str,
    *,
    header_lines: int,
    footer_lines: int,
) -> Tuple[str, bool]:
    """Normalize reference line breaks for a markdown document."""
    lines = text.splitlines()
    if not lines:
        return text, False
    header_end = _header_end(lines, header_lines)
    footer_start = _footer_start(lines, footer_lines)
    lines, list_updated = _normalize_reference_list_items(lines, header_end, footer_start)
    if list_updated:
        header_end = _header_end(lines, header_lines)
        footer_start = _footer_start(lines, footer_lines)
    updated = list_updated
    new_lines = list(lines)
    for para in _iter_paragraphs(lines):
        if para.end <= header_end or para.start >= footer_start:
            replacement = _rewrite_reference_paragraph(para.lines)
            if replacement is None:
                continue
            new_lines[para.start : para.end + 1] = replacement
            updated = True
    if not updated:
        return text, False
    return '\n'.join(new_lines) + '\n', True


def _run(args: SimpleNamespace) -> int:
    """Run the normalization over the requested files."""
    changed: List[Path] = []
    for path in _iter_markdown_files(args.paths):
        text = read_text(path, encoding='utf-8')
        normalized, updated = _normalize_text(
            text,
            header_lines=args.header_lines,
            footer_lines=args.footer_lines,
        )
        if updated and normalized != text:
            changed.append(path)
            if not args.check:
                write_text(path, normalized, encoding='utf-8', newline='\n')

    if changed:
        if args.check:
            for path in changed:
                emit_line(f'Needs reference break normalization: {path.relative_to(ROOT)}')
            return 1
        for path in changed:
            emit_line(f'Normalized reference breaks: {path.relative_to(ROOT)}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
