"""Normalize reference line breaks in Markdown headers/footers and reference lists."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
import textwrap
from pathlib import Path
from collections.abc import Iterable
from re import Match
from typing import Protocol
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
from di_effect_tooling.repo.runtime.markdown.fences import update_fence_state
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from attrs import frozen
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
HEADER_LINE_LIMIT = 60
FOOTER_LINE_LIMIT = 60
MIN_REFERENCE_MATCHES = 2
LIST_PREFIXES = ('- ', '* ', '+ ')
SKIP_PREFIXES = ('#', '>', '|')
REFERENCE_SENTENCE_RE = re.compile(r'(?:(?<=^)|(?<=\.\s))(\*\*?(?:For|See)\b)')
INLINE_MARKUP_TOKENS = ('](', '`')
LINE_LENGTH_LIMIT = 88
MIN_CODE_SPAN_LEN = 2
REFERENCE_DEFINITION_RE = re.compile(r'^\[([^\]]+)\]:\s+\S+')
STANDALONE_INLINE_LINK_RE = re.compile(
    r'^(?P<prefix>\s*(?:>\s*)?(?:(?:[-*+]|\d+[.)])\s+)?(?:\*\*)?\(?)'
    r'\[(?P<label>[^\]\n]+)\]\((?P<target>[^)\n]+)\)'
    r'(?P<suffix>\**[\\\]\),.;:]*\**)$'
)
STANDALONE_IMAGE_LINK_RE = re.compile(
    r'^(?P<prefix>\s*(?:>\s*)?(?:(?:[-*+]|\d+[.)])\s+)?)'
    r'\[!\[(?P<alt>[^\]\n]+)\]\((?P<image>[^)\n]+)\)\]\((?P<target>[^)\n]+)\)'
    r'(?P<suffix>\**[\\\]\),.;:]*\**)$'
)
REFERENCE_ROLE_PREFIXES = (
    (('packages/', '.githooks/', 'tools/', 'examples/'), 'implementation'),
    (('tests/', '.github/', '.gitlab/'), 'proof'),
    (('resources/schema/', 'schemas/'), 'schema'),
    (('var/',), 'evidence'),
    (('docs/guides/reference/', 'docs/operations/'), 'runbook'),
    (('docs/_meta/', '.config/'), 'registry'),
    (('resources/',), 'resource'),
    (('skills/',), 'workflow'),
    (('docs/adr/', 'docs/dec/', 'openspec/', 'system/', 'rules/'), 'authority'),
)
REFERENCE_ROLE_EXACTS = {
    '.gitlab-ci.yml': 'proof',
    'AGENTS.md': 'authority',
    'CHANGELOG.md': 'authority',
    'CONTRIBUTING.md': 'authority',
    'LICENSE': 'authority',
    'README.md': 'authority',
}
REFERENCE_ROLE_SUFFIXES = ((('.json', '.lock', '.toml', '.yaml', '.yml'), 'registry'),)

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
    check: bool = check_option(help_text='Check only; no files are modified.'),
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
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: list[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize reference line breaks in markdown files."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _RunArgs(Protocol):
    check: bool
    paths: list[Path]
    header_lines: int
    footer_lines: int


@frozen
class _Paragraph:
    start: int
    end: int
    lines: tuple[str, ...]


def _iter_markdown_files(paths: list[Path]) -> list[Path]:
    return resolve_doc_paths(
        ROOT,
        paths=paths or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


def _header_end(lines: list[str], limit: int) -> int:
    for idx, line in enumerate(lines):
        if line.startswith('## '):
            return idx
    return min(len(lines) - 1, max(limit, 0))


def _footer_start(lines: list[str], limit: int) -> int:
    return max(len(lines) - max(limit, 0), 0)


def _iter_paragraphs(lines: list[str]) -> Iterable[_Paragraph]:
    fence = None
    fence_len = 0
    start = None
    for idx, line in enumerate(lines):
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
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
    stripped = line.lstrip()
    return any(stripped.startswith(prefix) for prefix in LIST_PREFIXES)


def _is_skipped_block(line: str) -> bool:
    stripped = line.lstrip()
    return stripped.startswith(SKIP_PREFIXES)


def _strip_list_prefix(line: str) -> str:
    stripped = line.lstrip()
    for prefix in LIST_PREFIXES:
        if stripped.startswith(prefix):
            return stripped[len(prefix) :]
    return stripped


def _reference_matches(text: str) -> list[Match[str]]:
    return list(REFERENCE_SENTENCE_RE.finditer(text))


def _contains_inline_markup(line: str) -> bool:
    return any(token in line for token in INLINE_MARKUP_TOKENS)


def _split_reference_paragraph(text: str, matches: list[Match[str]]) -> list[str]:
    if not matches or matches[0].start() != 0:
        return []
    segments: list[str] = []
    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        segments.append(text[start:end].strip())
    return segments


def _rewrite_reference_paragraph(lines: tuple[str, ...]) -> list[str] | None:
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
    indent_match = re.match(r'^(\s*)', lines[0])
    indent = indent_match.group(1) if indent_match else ''
    return [f'{indent}- {segment}' for segment in segments]


def _normalize_reference_list_items(  # noqa: C901
    lines: list[str],
    header_end: int,
    footer_start: int,
) -> tuple[list[str], bool]:
    updated = False
    new_lines: list[str] = []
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
        block_lines = [line]
        cursor = idx + 1
        while cursor < len(lines):
            next_line = lines[cursor]
            if not next_line.strip():
                break
            if _is_list_item(next_line):
                break
            if next_line == next_line.lstrip():
                break
            block_lines.append(next_line)
            cursor += 1
        if len(block_lines) == 1:
            new_lines.append(line)
            idx += 1
            continue
        if any(_contains_inline_markup(candidate) for candidate in block_lines):
            new_lines.extend(block_lines)
            idx = cursor
            continue
        merged = block_lines[0].rstrip()
        for candidate in block_lines[1:]:
            merged = f'{merged} {candidate.strip()}'
        updated = True
        new_lines.append(merged)
        idx = cursor
    return new_lines, updated


def _existing_reference_ids(lines: list[str]) -> set:
    ids = set()
    for line in lines:
        match = REFERENCE_DEFINITION_RE.match(line)
        if match:
            ids.add(match.group(1).lower())
    return ids


def _next_reference_id(used_ids: set, index: int) -> str:
    while True:
        reference_id = f'ref-{index}'
        if reference_id not in used_ids:
            used_ids.add(reference_id)
            return reference_id
        index += 1


def _drop_trailing_token(text: str, token: str) -> str:
    if text.endswith(token):
        return text[: -len(token)]
    return text


def _visible_link_prefix(prefix: str) -> str:
    return _drop_trailing_token(_drop_trailing_token(prefix, '**'), '(')


def _visible_link_suffix(prefix: str, suffix: str) -> str:
    normalized = _drop_trailing_token(suffix, '**')
    if prefix.endswith('(') and normalized.startswith(')'):
        return normalized[1:]
    return normalized


def _continuation_indent(prefix: str) -> str:
    leading = prefix[: len(prefix) - len(prefix.lstrip())]
    stripped = prefix.lstrip()
    marker_match = re.match(r'(?:(?:[-*+]|\d+[.)])\s+)', stripped)
    if marker_match is None:
        return leading + '  '
    return leading + ' ' * len(marker_match.group(0))


def _unwrap_code_label(label: str) -> tuple[str, bool]:
    if label.startswith('`') and label.endswith('`') and len(label) >= MIN_CODE_SPAN_LEN:
        return label[1:-1], True
    return label, False


def _split_path_text(text: str, width: int) -> list[str]:
    chunks: list[str] = []
    current = ''
    parts = text.split('/')
    tokens = [f'{part}/' for part in parts[:-1]] + parts[-1:]
    for token in tokens:
        if not token:
            continue
        if len(token) > width:
            if current:
                chunks.append(current.rstrip('/'))
                current = ''
            chunks.extend(textwrap.wrap(token, width=max(width, 1), break_long_words=True))
            continue
        candidate = current + token
        if current and len(candidate) > width:
            chunks.append(current.rstrip('/'))
            current = token
            continue
        current = candidate
    if current:
        chunks.append(current.rstrip('/'))
    return chunks


def _split_label_text(label: str, width: int) -> list[str]:
    if '/' in label:
        return _split_path_text(label, width)
    wrapped = textwrap.wrap(
        label,
        width=max(width, 1),
        break_long_words=False,
        break_on_hyphens=False,
    )
    if wrapped and all(len(line) <= width for line in wrapped):
        return wrapped
    return textwrap.wrap(label, width=max(width, 1), break_long_words=True)


def _expanded_reference_link_lines(
    *,
    prefix: str,
    label: str,
    target: str,
    reference_id: str,
    suffix: str,
) -> list[str]:
    visible_prefix = _visible_link_prefix(prefix)
    visible_suffix = _visible_link_suffix(prefix, suffix)
    continuation = _continuation_indent(visible_prefix)
    raw_label, is_code = _unwrap_code_label(label)
    width = LINE_LENGTH_LIMIT - len(visible_prefix) - (2 if is_code else 0)
    chunks = _split_label_text(raw_label, width)
    if not chunks:
        return []
    rendered_chunks = [f'`{chunk}`' for chunk in chunks] if is_code else chunks
    lines = [visible_prefix + rendered_chunks[0]]
    lines.extend(continuation + chunk for chunk in rendered_chunks[1:])
    role_label = _reference_role_label(target)
    reference_line = f'{continuation}([{role_label}][{reference_id}]){visible_suffix}'
    if len(reference_line) > LINE_LENGTH_LIMIT:
        return []
    lines.append(reference_line)
    return lines


def _reference_role_label(target: str) -> str:
    normalized = _normalize_reference_target(target)
    if _is_external_reference_target(normalized):
        return 'external'
    if role := REFERENCE_ROLE_EXACTS.get(normalized):
        return role
    for prefixes, role in REFERENCE_ROLE_PREFIXES:
        if normalized.startswith(prefixes):
            return role
    for suffixes, role in REFERENCE_ROLE_SUFFIXES:
        if normalized.endswith(suffixes):
            return role
    return _concrete_reference_label(normalized)


def _normalize_reference_target(target: str) -> str:
    token = target.strip()
    if token.startswith('#'):
        return token
    token = token.split('#', 1)[0].split('?', 1)[0].strip()
    while token.startswith('../'):
        token = token[3:]
    while token.startswith('./'):
        token = token[2:]
    return token.lstrip('/')


def _is_external_reference_target(normalized: str) -> bool:
    return bool(re.match(r'^[a-z][a-z0-9+.-]*:', normalized, flags=re.IGNORECASE))


def _concrete_reference_label(normalized: str) -> str:
    if normalized.startswith('#'):
        return 'section'
    label = normalized.rstrip('/').rsplit('/', 1)[-1].strip()
    if not label:
        return 'target'
    if label.casefold() in {'reference', 'source'}:
        return 'target'
    return label


def _normalize_standalone_inline_links(lines: list[str]) -> tuple[list[str], bool]:
    updated = False
    new_lines: list[str] = []
    definitions: list[str] = []
    used_ids = _existing_reference_ids(lines)
    reference_index = 1
    fence = None
    fence_len = 0
    for line in lines:
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None or len(line) <= LINE_LENGTH_LIMIT:
            new_lines.append(line)
            continue
        stripped = line.lstrip()
        if stripped.startswith('|') or REFERENCE_DEFINITION_RE.match(stripped):
            new_lines.append(line)
            continue
        image_match = STANDALONE_IMAGE_LINK_RE.match(line)
        if image_match is not None:
            image_reference_id = _next_reference_id(used_ids, reference_index)
            reference_index += 1
            target_reference_id = _next_reference_id(used_ids, reference_index)
            reference_index += 1
            replacement = '{}[![{}][{}]][{}]{}'.format(
                image_match.group('prefix'),
                image_match.group('alt'),
                image_reference_id,
                target_reference_id,
                image_match.group('suffix'),
            )
            if len(replacement) > LINE_LENGTH_LIMIT:
                new_lines.append(line)
                continue
            new_lines.append(replacement)
            definitions.append('[{}]: {}'.format(image_reference_id, image_match.group('image')))
            definitions.append('[{}]: {}'.format(target_reference_id, image_match.group('target')))
            updated = True
            continue
        match = STANDALONE_INLINE_LINK_RE.match(line)
        if match is None:
            new_lines.append(line)
            continue
        reference_id = _next_reference_id(used_ids, reference_index)
        reference_index += 1
        replacement = '{}[{}][{}]{}'.format(
            match.group('prefix'),
            match.group('label'),
            reference_id,
            match.group('suffix'),
        )
        replacement_lines = (
            [replacement]
            if len(replacement) <= LINE_LENGTH_LIMIT
            else _expanded_reference_link_lines(
                prefix=match.group('prefix'),
                label=match.group('label'),
                target=match.group('target'),
                reference_id=reference_id,
                suffix=match.group('suffix'),
            )
        )
        if not replacement_lines or any(
            len(candidate) > LINE_LENGTH_LIMIT for candidate in replacement_lines
        ):
            new_lines.append(line)
            continue
        new_lines.extend(replacement_lines)
        definitions.append('[{}]: {}'.format(reference_id, match.group('target')))
        updated = True
    if not definitions:
        return new_lines, updated
    if new_lines and new_lines[-1].strip():
        new_lines.append('')
    new_lines.extend(definitions)
    return new_lines, True


def _normalize_text(
    text: str,
    *,
    header_lines: int,
    footer_lines: int,
) -> tuple[str, bool]:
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
    new_lines, link_updated = _normalize_standalone_inline_links(new_lines)
    updated = updated or link_updated
    if not updated:
        return text, False
    return '\n'.join(new_lines) + '\n', True


def _run(args: _RunArgs) -> int:
    changed: list[Path] = []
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
                write_text_path(path, normalized, encoding='utf-8', newline='\n')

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

main = typer_app_main(app)
