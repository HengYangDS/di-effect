"""Validate Markdown structure rules (thematic breaks, tables)."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CACHE_ENV = 'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/markdown_structure.json')


FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
MIN_TABLE_COLS = 2
MAX_TABLE_COLS = 9
MIN_TABLE_DASHES = 3
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$')
TABLE_SEP_CELL_RE = re.compile(r'^:?-{3,}:?$')
THEMATIC_BREAK_MARKERS = {'-'}
MIN_BREAK_LEN = 3
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(
    help='Validate Markdown structure rules (thematic breaks, tables).', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip markdown structure checks when inputs are unchanged.',
    ),
    cache_path: Optional[str] = typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the markdown structure check."""
    args = SimpleNamespace(paths=paths, cache=cache, cache_path=cache_path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    issues = []

    candidates = resolve_doc_paths(root, paths=args.paths, repo_root=root)
    if not candidates:
        emit_check_skip('Markdown structure', reason='no markdown files to check')
        return 0

    cache_enabled = _resolve_cache_enabled(args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(candidates, root)
        cached = cache_entries.get(_cache_key(), {}) if fingerprint else {}
        if cached.get('fingerprint') == fingerprint:
            emit_check_skip('Markdown structure', reason='cache hit')
            return 0

    for path in candidates:
        rel_path = path.relative_to(root)
        if _should_skip_structure_checks(rel_path):
            continue
        issues.extend(_check_file(path, rel_path.as_posix()))

    if issues:
        emit_check_failure_report(
            'Markdown structure',
            issues=issues,
            hint='keep thematic breaks before H2 headings and ensure tables use valid separators with consistent column counts',
        )
        return 1

    if cache_enabled and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_check_success('Markdown structure')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve cache enablement from CLI/env defaults."""
    return resolve_cache_enabled(value=value, env_name=CACHE_ENV, default=False)


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path from CLI/env defaults."""
    return resolve_cache_path(
        root=root,
        value=value,
        env_name=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
    )


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'markdown_structure'


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
    return load_cache_entries(path)


def _save_cache(path: Path, entries: dict) -> None:
    """Persist cache entries to disk."""
    save_cache_entries(path=path, entries=entries, version=CACHE_VERSION)


def _should_skip_structure_checks(rel_path: Path) -> bool:
    """Return True when structure checks should skip one generated doc path."""
    return rel_path.parts[:2] == ('docs', '_generated')


def _normalize_fingerprint_paths(paths: List[Path], root: Path) -> List[Path]:
    """Normalize and resolve candidate paths for fingerprinting."""
    resolved: List[Path] = []
    for path in paths:
        normalized = path if path.is_absolute() else root / path
        resolved.append(_safe_resolve(normalized))
    return resolved


def _safe_resolve(path: Path) -> Path:
    """Resolve paths, handling Windows long-path prefixes when needed."""
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    if os.name != 'nt':
        return resolved
    path_str = str(resolved)
    if path_str.startswith('\\\\?\\'):
        return resolved
    if len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return resolved
    if path_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + path_str.lstrip('\\'))
    return Path('\\\\?\\' + path_str)


def _script_token() -> Optional[str]:
    """Return a fingerprint token for this script."""
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(Path(__file__).resolve().as_posix(), stat.st_mtime_ns, stat.st_size)


def _compute_fingerprint(paths: List[Path], root: Path) -> Optional[str]:
    """Compute a cache fingerprint for inputs and this script."""
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    script_token = _script_token()
    if script_token:
        tokens.append('script:{0}'.format(script_token))
    for path in sorted(_normalize_fingerprint_paths(paths, root)):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _update_cache(
    cache_path: Optional[Path], cache_entries: Optional[dict], fingerprint: str
) -> None:
    """Update cache entries with the latest fingerprint."""
    if cache_path is None or cache_entries is None:
        return
    cache_entries[_cache_key()] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


def _split_table_cells(line: str) -> list:
    """Split a markdown table row into cells."""
    stripped = line.strip()
    if stripped.startswith('|'):
        stripped = stripped[1:]
    if stripped.endswith('|'):
        stripped = stripped[:-1]
    cells = []
    current = []
    escape = False
    for ch in stripped:
        if escape:
            current.append(ch)
            escape = False
        elif ch == '\\':
            escape = True
        elif ch == '|':
            cells.append(''.join(current).strip())
            current = []
        else:
            current.append(ch)
    if escape:
        current.append('\\')
    cells.append(''.join(current).strip())
    return cells


def _has_pipe_edges(line: str) -> bool:
    """Return True when a line starts and ends with a pipe."""
    stripped = line.strip()
    return stripped.startswith('|') and stripped.endswith('|')


def _looks_like_separator(line: str) -> bool:
    """Return True when a line resembles a table separator."""
    stripped = line.strip()
    if not stripped:
        return False
    if '|' not in stripped or '-' not in stripped:
        return False
    allowed = {'|', ':', '-', ' '}
    return all(ch in allowed for ch in stripped)


def _valid_separator_cell(cell: str) -> bool:
    """Return True when a separator cell is valid."""
    return bool(TABLE_SEP_CELL_RE.match(cell.strip()))


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> tuple:
    """Return updated fenced-block state."""
    fence_match = FENCE_RE.match(line)
    if not fence_match:
        return fence, fence_len, False
    fence_chars = fence_match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _content_flags(lines: list) -> List[bool]:
    """Return content flags."""
    flags = [False] * len(lines)
    in_frontmatter = bool(lines) and lines[0].strip() == '---'
    fence = None
    fence_len = 0
    for idx, line in enumerate(lines):
        line_no = idx + 1
        if in_frontmatter:
            if line_no != 1 and line.strip() == '---':
                in_frontmatter = False
            continue
        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue
        flags[idx] = True
    return flags


def _next_non_empty(lines: list, flags: List[bool], start: int) -> Optional[int]:
    """Return the next non-empty content line index."""
    for idx in range(start, len(lines)):
        if flags[idx] and lines[idx].strip():
            return idx
    return None


def _prev_non_empty(lines: list, flags: List[bool], start: int) -> Optional[int]:
    """Return the previous non-empty content line index."""
    for idx in range(start, -1, -1):
        if flags[idx] and lines[idx].strip():
            return idx
    return None


def _is_thematic_break(line: str) -> bool:
    """Return whether thematic break."""
    stripped = line.strip()
    if not stripped:
        return False
    condensed = ''.join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < MIN_BREAK_LEN:
        return False
    marker = condensed[0]
    if marker not in THEMATIC_BREAK_MARKERS:
        return False
    return all(ch == marker for ch in condensed)


def _check_thematic_breaks(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check thematic breaks."""
    errors = []
    seen_first_h2 = False

    idx = 0
    while idx < len(lines):
        if not flags[idx]:
            idx += 1
            continue

        line = lines[idx]
        line_no = idx + 1

        if _is_thematic_break(line):
            next_idx = _next_non_empty(lines, flags, idx + 1)
            if next_idx is None or not lines[next_idx].startswith('## '):
                errors.append(f'{rel_path}:{line_no} thematic break must precede an H2 heading')
            idx += 1
            continue

        stripped = line.lstrip()
        if stripped.startswith('## '):
            if seen_first_h2:
                prev_idx = _prev_non_empty(lines, flags, idx - 1)
                if prev_idx is None or not _is_thematic_break(lines[prev_idx]):
                    errors.append(f'{rel_path}:{line_no} missing thematic break before H2 heading')
            seen_first_h2 = True

        idx += 1

    return errors


def _check_tables(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check tables."""
    errors = []
    idx = 0
    while idx < len(lines):
        if not flags[idx]:
            idx += 1
            continue
        line = lines[idx]
        if '|' in line and idx + 1 < len(lines) and flags[idx + 1]:
            sep_line = lines[idx + 1]
            if TABLE_SEP_RE.match(sep_line):
                header_cells = _split_table_cells(line)
                sep_cells = _split_table_cells(sep_line)
                col_count = len(header_cells)
                if not _has_pipe_edges(line):
                    errors.append(f'{rel_path}:{idx + 1} table header must start and end with |')
                if not _has_pipe_edges(sep_line):
                    errors.append(f'{rel_path}:{idx + 2} table separator must start and end with |')
                if col_count < MIN_TABLE_COLS or col_count > MAX_TABLE_COLS:
                    errors.append(
                        f'{rel_path}:{idx + 1} table columns {col_count} out of range '
                        f'{MIN_TABLE_COLS}-{MAX_TABLE_COLS}'
                    )
                if any(cell == '' for cell in header_cells):
                    errors.append(f'{rel_path}:{idx + 1} table header has empty column labels')
                if len(sep_cells) != col_count:
                    errors.append(
                        f'{rel_path}:{idx + 2} table separator columns '
                        f'{len(sep_cells)} != {col_count}'
                    )
                if not all(_valid_separator_cell(cell) for cell in sep_cells):
                    errors.append(
                        f'{rel_path}:{idx + 2} table separator must use {MIN_TABLE_DASHES}+ '
                        'dashes with optional alignment colons'
                    )
                row_idx = idx + 2
                while row_idx < len(lines):
                    if not flags[row_idx]:
                        break
                    row_line = lines[row_idx]
                    if not row_line.strip():
                        break
                    if TABLE_SEP_RE.match(row_line):
                        break
                    if '|' not in row_line:
                        break
                    if not _has_pipe_edges(row_line):
                        errors.append(
                            f'{rel_path}:{row_idx + 1} table row must start and end with |'
                        )
                    row_cells = _split_table_cells(row_line)
                    if len(row_cells) != col_count:
                        errors.append(
                            f'{rel_path}:{row_idx + 1} table columns {len(row_cells)} '
                            f'!= {col_count}'
                        )
                    row_idx += 1
                idx = row_idx
                continue
            if _looks_like_separator(sep_line):
                errors.append(
                    f'{rel_path}:{idx + 2} invalid table separator; use {MIN_TABLE_DASHES}+ '
                    'dashes with optional alignment colons'
                )
        idx += 1
    return errors


def _check_file(path: Path, rel_path: str) -> list:
    """Check a markdown file for structural issues."""
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    errors = []
    flags = _content_flags(lines)

    errors.extend(_check_thematic_breaks(lines, flags, rel_path))
    errors.extend(_check_tables(lines, flags, rel_path))

    return errors


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
