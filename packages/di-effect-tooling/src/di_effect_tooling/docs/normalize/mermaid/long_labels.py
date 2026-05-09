"""Normalize Mermaid long labels by inserting deterministic line breaks."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.content.mermaid.labels import max_visible_segment_len
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Types and Constants
# ============================================================================

FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')
QUOTED_TEXT_RE = re.compile(r'"([^"\n]+)"')
BR_TAG_RE = re.compile(r'<br\s*/?>', re.IGNORECASE)
DEFAULT_MAX_SEGMENT_LEN = 18

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to normalize.',
)

app = typer.Typer(
    help='Normalize Mermaid long labels by inserting line breaks.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = check_option(help_text='Check only; no files are modified.'),
    max_segment_len: int = typer.Option(
        DEFAULT_MAX_SEGMENT_LEN,
        '--max-segment-len',
        help='Maximum visible characters per Mermaid label segment.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize Mermaid long labels in markdown files."""
    return run_local_prepared_command(
        locals(),
        post_prepare=_validate_run_args,
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_run_args(args: DynamicValue) -> None:
    if args.max_segment_len < 8:  # noqa: PLR2004
        raise typer.BadParameter('max-segment-len must be >= 8.')


def _run(args: DynamicValue) -> int:
    root = repo_root()
    candidates = resolve_doc_paths(root, paths=args.paths or [root], repo_root=root)
    if not candidates:
        emit_line('No markdown files to normalize.')
        return 0

    changed_files = 0
    rewritten_labels = 0
    for path in candidates:
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        normalized, changed, rewrites = _normalize_lines(
            lines,
            max_segment_len=args.max_segment_len,
        )
        if not changed:
            continue
        changed_files += 1
        rewritten_labels += rewrites
        rel = path.relative_to(root)
        emit_line(f'{rel}: normalized {rewrites} Mermaid long label(s)')
        if not args.check:
            body = '\n'.join(normalized).rstrip('\n')
            write_text_path(path, body + '\n', encoding='utf-8', newline='\n')

    if changed_files == 0:
        emit_line('No Mermaid long labels detected.')
        return 0

    emit_line(f'Files changed: {changed_files}; labels normalized: {rewritten_labels}')
    if args.check:
        return 1
    return 0


def _normalize_lines(lines: List[str], *, max_segment_len: int) -> Tuple[List[str], bool, int]:
    normalized: List[str] = []
    changed = False
    rewrites = 0
    in_mermaid = False
    fence_char = ''
    fence_len = 0

    for line in lines:
        stripped = line.strip()
        if not in_mermaid:
            match = FENCE_START_RE.match(stripped)
            if match:
                in_mermaid = True
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                normalized.append(line)
                continue
            normalized.append(line)
            continue

        end_match = FENCE_END_RE.match(stripped)
        if (
            end_match
            and end_match.group(1)[0] == fence_char
            and len(end_match.group(1)) >= fence_len
        ):
            in_mermaid = False
            fence_char = ''
            fence_len = 0
            normalized.append(line)
            continue

        if stripped.startswith('%%'):
            normalized.append(line)
            continue

        updated_line, line_rewrites = _rewrite_long_labels_in_line(
            line,
            max_segment_len=max_segment_len,
        )
        if line_rewrites > 0:
            changed = True
            rewrites += line_rewrites
        normalized.append(updated_line)
    return normalized, changed, rewrites


def _rewrite_long_labels_in_line(line: str, *, max_segment_len: int) -> Tuple[str, int]:
    matches = list(QUOTED_TEXT_RE.finditer(line))
    if not matches:
        return line, 0
    updated = line
    rewrites = 0
    for match in reversed(matches):
        label = match.group(1)
        normalized_label = _normalize_label_text(label, max_segment_len=max_segment_len)
        if normalized_label == label:
            continue
        updated = updated[: match.start(1)] + normalized_label + updated[match.end(1) :]
        rewrites += 1
    return updated, rewrites


def _normalize_label_text(label: str, *, max_segment_len: int) -> str:
    text = label.strip()
    if not text:
        return label
    if '://' in text or text.startswith('http'):
        return label
    if max_visible_segment_len(text) <= max_segment_len:
        return label

    plain_text = BR_TAG_RE.sub(' ', text)
    wrapped = _wrap_text(plain_text, max_segment_len=max_segment_len)
    if len(wrapped) <= 1:
        return label
    return '<br/>'.join(wrapped)


def _wrap_text(text: str, *, max_segment_len: int) -> List[str]:
    words = [word for word in text.split() if word]
    if not words:
        return []

    segments: List[str] = []
    current = ''
    for word in words:
        if len(word) > max_segment_len:
            if current:
                segments.append(current)
                current = ''
            segments.extend(_chunk_word(word, max_segment_len))
            continue
        if not current:
            current = word
            continue
        if len(current) + 1 + len(word) <= max_segment_len:
            current = f'{current} {word}'
            continue
        segments.append(current)
        current = word
    if current:
        segments.append(current)
    return segments


def _chunk_word(word: str, max_segment_len: int) -> List[str]:
    return [word[idx : idx + max_segment_len] for idx in range(0, len(word), max_segment_len)]


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
