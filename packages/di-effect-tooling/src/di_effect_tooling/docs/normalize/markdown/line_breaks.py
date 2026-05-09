"""Normalize Markdown line breaks for strict line-length policy."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
import textwrap
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing_extensions import Protocol
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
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
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Bootstrap
# ============================================================================

ROOT = repo_root()
FALLBACK_LINE_LENGTH_LIMIT = 100


def _load_markdown_line_length(path: Path) -> int:
    """Return the Markdown line length from the format-style SSOT."""
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except OSError:
        return FALLBACK_LINE_LENGTH_LIMIT
    markdown = mapping_or_empty(payload.get('markdown'))
    value = markdown.get('line_length')
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return FALLBACK_LINE_LENGTH_LIMIT


# ============================================================================
# Types and Constants
# ============================================================================

FORMAT_STYLE_CONFIG = ROOT / '.config/lint/toml/format-style.toml'
LINE_LENGTH_LIMIT = _load_markdown_line_length(FORMAT_STYLE_CONFIG)
MIN_WRAPPED_CODE_CHUNKS = 2
EXCLUDE_ROOTS = set(DEFAULT_SKIP_ROOTS)
EXCLUDE_PARTS = set(DEFAULT_SKIP_PARTS)
LIST_ITEM_RE = re.compile(r'^(?P<indent>\s*)(?P<marker>(?:[-*+]|\d+[.)])\s+)(?P<body>.*)$')
CODE_SPAN_LINE_RE = re.compile(
    r'^(?P<prefix>\s*(?:(?:[-*+]|\d+[.)])\s+)?)'
    r'`(?P<code>[^`]+)`(?P<suffix>[\]\),.;:]*\**)$'
)
REFERENCE_DEFINITION_RE = re.compile(r'^\s{0,3}\[[^\]]+\]:\s+')
SKIP_PREFIXES = ('#', '>', '|', '<!--', '<', '```', '~~~')
COMMAND_PREFIXES = (
    './di-effect ',
    'di-effect ',
    'docker ',
    'git ',
    'glab ',
    'mdformat ',
    'pip ',
    'pytest ',
    'python ',
    'ruff ',
    'vale ',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Normalize Markdown line breaks.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to normalize (defaults to repo scan).',
)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = check_option(help_text='Check only; no files are modified.'),
    line_length: int = typer.Option(
        LINE_LENGTH_LIMIT,
        '--line-length',
        help='Maximum rendered Markdown source line length.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Normalize Markdown line breaks in selected files."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


# ============================================================================
# Public API
# ============================================================================


def normalize_markdown_line_breaks(
    text: str,
    *,
    line_length: int = LINE_LENGTH_LIMIT,
) -> Tuple[str, bool]:
    """Return Markdown text with strict line breaks normalized."""
    return _normalize_text(text, line_length=line_length)


# ============================================================================
# Private Helpers
# ============================================================================


class _RunArgs(Protocol):
    """Runtime arguments used by this command."""

    check: bool
    paths: List[Path]
    line_length: int


def _iter_markdown_files(paths: Sequence[Path]) -> List[Path]:
    return resolve_doc_paths(
        ROOT,
        paths=list(paths) or [ROOT],
        repo_root=ROOT,
        skip_roots=EXCLUDE_ROOTS,
        skip_parts=EXCLUDE_PARTS,
    )


def _is_frontmatter_boundary(line: str, line_no: int, in_frontmatter: bool) -> bool:
    return line.strip() == '---' and (line_no == 1 or in_frontmatter)


def _is_structural_line(line: str) -> bool:
    stripped = line.lstrip()
    if not stripped:
        return True
    if stripped.startswith(SKIP_PREFIXES):
        return True
    return bool(REFERENCE_DEFINITION_RE.match(line))


def _continuation_indent(prefix: str) -> str:
    marker_match = re.match(r'^(?P<indent>\s*)(?P<marker>(?:[-*+]|\d+[.)])\s+)', prefix)
    if marker_match is None:
        return prefix[: len(prefix) - len(prefix.lstrip())]
    return marker_match.group('indent') + ' ' * len(marker_match.group('marker'))


def _wrap_code_span_line(line: str, *, line_length: int) -> Optional[List[str]]:
    if len(line) <= line_length:
        return None
    match = CODE_SPAN_LINE_RE.match(line)
    if match is None:
        return None
    prefix = match.group('prefix')
    code = match.group('code')
    suffix = match.group('suffix')
    continuation = _continuation_indent(prefix)
    chunk_width = min(
        line_length - len(prefix) - 1,
        line_length - len(continuation) - len(suffix) - 1,
    )
    if chunk_width < 1:
        return None
    chunks = _wrap_unquoted_code(code, width=chunk_width)
    if len(chunks) < MIN_WRAPPED_CODE_CHUNKS:
        return _fenced_code_span_lines(prefix=prefix, code=code, suffix=suffix)
    lines = [f'{prefix}`{chunks[0]}']
    lines.extend(f'{continuation}{chunk}' for chunk in chunks[1:-1])
    lines.append(f'{continuation}{chunks[-1]}`{suffix}')
    if any(len(candidate) > line_length for candidate in lines):
        return _fenced_code_span_lines(prefix=prefix, code=code, suffix=suffix)
    return lines


def _wrap_unquoted_code(code: str, *, width: int) -> List[str]:
    chunks = textwrap.wrap(
        code,
        width=width,
        break_long_words=False,
        break_on_hyphens=False,
    )
    if chunks and all(len(chunk) <= width for chunk in chunks):
        return chunks
    return []


def _fenced_code_span_lines(
    *,
    prefix: str,
    code: str,
    suffix: str,
) -> Optional[List[str]]:
    if ')' in suffix or ']' in suffix:
        return None
    language = _code_block_language(code)
    list_match = re.match(r'^(?P<indent>\s*)(?P<marker>(?:[-*+]|\d+[.)])\s+)$', prefix)
    if list_match is not None:
        code_indent = list_match.group('indent') + ' ' * len(list_match.group('marker'))
        return [
            f'{prefix}{_code_block_label(code)}:',
            '',
            f'{code_indent}```{language}',
            f'{code_indent}{code}',
            f'{code_indent}```',
            '',
        ]
    indent = prefix[: len(prefix) - len(prefix.lstrip())]
    return [
        '',
        f'{indent}```{language}',
        f'{indent}{code}',
        f'{indent}```',
        '',
    ]


def _code_block_language(code: str) -> str:
    return 'shell' if _is_shell_like_code(code) else 'text'


def _code_block_label(code: str) -> str:
    if _is_environment_assignment(code):
        return 'Environment'
    if _is_shell_like_code(code):
        return 'Command'
    if '/' in code:
        return 'Path'
    return 'Value'


def _is_shell_like_code(code: str) -> bool:
    stripped = code.strip()
    return stripped.startswith(COMMAND_PREFIXES) or _is_environment_assignment(stripped)


def _is_environment_assignment(code: str) -> bool:
    name, separator, _value = code.partition('=')
    return bool(separator) and name.isupper() and ' ' not in name


def _wrap_markdown_line(line: str, *, line_length: int) -> Optional[List[str]]:
    if len(line) <= line_length:
        return None
    match = LIST_ITEM_RE.match(line)
    if match is not None:
        return _wrap_text_body(
            match.group('body'),
            initial_indent=match.group('indent') + match.group('marker'),
            subsequent_indent=match.group('indent') + ' ' * len(match.group('marker')),
            line_length=line_length,
        )
    indent = line[: len(line) - len(line.lstrip())]
    return _wrap_text_body(
        line.strip(),
        initial_indent=indent,
        subsequent_indent=indent,
        line_length=line_length,
    )


def _wrap_text_body(
    body: str,
    *,
    initial_indent: str,
    subsequent_indent: str,
    line_length: int,
) -> Optional[List[str]]:
    if not body:
        return None
    wrapped = textwrap.wrap(
        body,
        width=line_length,
        initial_indent=initial_indent,
        subsequent_indent=subsequent_indent,
        break_long_words=False,
        break_on_hyphens=False,
    )
    if not wrapped:
        return None
    if any(len(candidate) > line_length for candidate in wrapped):
        return None
    if len(wrapped) == 1 and wrapped[0] == f'{initial_indent}{body}':
        return None
    return wrapped


def _normalize_content_line(
    line: str,
    *,
    line_length: int,
) -> Tuple[List[str], bool]:
    if _is_structural_line(line):
        return [line], False
    code_lines = _wrap_code_span_line(line, line_length=line_length)
    if code_lines is not None:
        return code_lines, True
    wrapped = _wrap_markdown_line(line, line_length=line_length)
    if wrapped is not None:
        return wrapped, True
    return [line], False


def _normalize_text(
    text: str,
    *,
    line_length: int,
) -> Tuple[str, bool]:
    lines = text.splitlines()
    if not lines:
        return text, False
    normalized: List[str] = []
    changed = False
    in_frontmatter = False
    fence = None
    fence_len = 0
    for line_no, line in enumerate(lines, start=1):
        if _is_frontmatter_boundary(line, line_no, in_frontmatter):
            in_frontmatter = not in_frontmatter
            normalized.append(line)
            continue
        if in_frontmatter:
            normalized.append(line)
            continue
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            normalized.append(line)
            continue
        replacement, updated = _normalize_content_line(line, line_length=line_length)
        normalized.extend(replacement)
        changed = changed or updated
    normalized, blank_changed = _collapse_extra_blank_lines(normalized)
    changed = changed or blank_changed
    if not changed:
        return text, False
    suffix = '\n' if text.endswith('\n') else ''
    return '\n'.join(normalized) + suffix, True


def _collapse_extra_blank_lines(lines: List[str]) -> Tuple[List[str], bool]:
    normalized: List[str] = []
    changed = False
    fence = None
    fence_len = 0
    previous_blank = False
    for line in lines:
        fence, fence_len, is_fence = update_fence_state(line, fence, fence_len)
        in_fence = is_fence or fence is not None
        if not in_fence and not line.strip():
            if previous_blank:
                changed = True
                continue
            previous_blank = True
            normalized.append(line)
            continue
        previous_blank = False
        normalized.append(line)
    return normalized, changed


def _run(args: _RunArgs) -> int:
    changed: List[Path] = []
    for path in _iter_markdown_files(args.paths):
        text = read_text(path, encoding='utf-8')
        normalized, updated = _normalize_text(text, line_length=args.line_length)
        if updated and normalized != text:
            changed.append(path)
            if not args.check:
                write_text_path(path, normalized, encoding='utf-8', newline='\n')

    if changed:
        if args.check:
            for path in changed:
                emit_line(f'Needs line-break normalization: {path.relative_to(ROOT)}')
            return 1
        for path in changed:
            emit_line(f'Normalized line breaks: {path.relative_to(ROOT)}')
        return 0
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
