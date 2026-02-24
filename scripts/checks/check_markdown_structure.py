"""Validate Markdown structure rules (headings, tables)."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CACHE_ENV = 'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MARKDOWN_STRUCTURE_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/markdown_structure.json')


FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
TABLE_SEP_RE = re.compile(r'^\s*\|?\s*:?[-]+:?\s*(\|\s*:?[-]+:?\s*)+\|?\s*$')
SETEXT_RE = re.compile(r'^\s*=+\s*$')
MAX_HEADING_LEVEL = 6
THEMATIC_BREAK_MARKERS = {'-'}
MIN_BREAK_LEN = 3

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(
    help='Validate Markdown structure rules (headings, tables).', add_completion=False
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
        emit_line('No markdown files to check.')
        return 0

    cache_enabled = _resolve_cache_enabled(args.cache)
    cache_path = _resolve_cache_path(root, args.cache_path) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(candidates, root)
        cached = cache_entries.get(_cache_key(), {}) if fingerprint else {}
        if cached.get('fingerprint') == fingerprint:
            emit_line('Markdown structure cache hit; skipping.')
            return 0

    for path in candidates:
        rel_path = path.relative_to(root)
        issues.extend(_check_file(path, str(rel_path)))

    if issues:
        emit_line('Markdown structure issues detected:')
        for item in issues:
            emit_line(f'- {item}')
        emit_line('Keep heading hierarchy (no jumps) and consistent table column counts.')
        return 1

    if cache_enabled and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_line('Markdown structure check passed.')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    if value is not None:
        return value
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    if value:
        return Path(value).expanduser().resolve()
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


def _cache_key() -> str:
    return 'markdown_structure'


def _load_cache(path: Path) -> dict:
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cache(path: Path, entries: dict) -> None:
    payload = {'version': CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _normalize_fingerprint_paths(paths: List[Path], root: Path) -> List[Path]:
    resolved: List[Path] = []
    for path in paths:
        normalized = path if path.is_absolute() else root / path
        resolved.append(normalized.resolve())
    return resolved


def _script_token() -> Optional[str]:
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(Path(__file__).resolve().as_posix(), stat.st_mtime_ns, stat.st_size)


def _compute_fingerprint(paths: List[Path], root: Path) -> Optional[str]:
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
    if cache_path is None or cache_entries is None:
        return
    cache_entries[_cache_key()] = {'fingerprint': fingerprint}
    _save_cache(cache_path, cache_entries)


def _split_table_cells(line: str) -> list:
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


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> tuple:
    """Build update fence state."""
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
    """Return next non empty."""
    for idx in range(start, len(lines)):
        if flags[idx] and lines[idx].strip():
            return idx
    return None


def _prev_non_empty(lines: list, flags: List[bool], start: int) -> Optional[int]:
    """Return prev non empty."""
    for idx in range(start, -1, -1):
        if flags[idx] and lines[idx].strip():
            return idx
    return None


def _heading_level(stripped: str) -> Optional[int]:
    """Return heading level."""
    if not stripped.startswith('#'):
        return None
    count = 0
    for ch in stripped:
        if ch == '#':
            count += 1
        else:
            break
    if 1 <= count <= MAX_HEADING_LEVEL and stripped[count : count + 1] == ' ':
        return count
    return None


def _is_thematic_break(line: str) -> bool:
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


def _check_heading_hierarchy(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check heading hierarchy."""
    errors = []
    last_heading = None
    for idx, line in enumerate(lines):
        if not flags[idx]:
            continue
        heading = _heading_level(line.lstrip())
        if heading is None:
            continue
        if last_heading is not None and heading > last_heading + 1:
            errors.append(f'{rel_path}:{idx + 1} heading jump {last_heading} -> {heading}')
        last_heading = heading
    return errors


def _check_setext_headings(lines: list, flags: List[bool], rel_path: str) -> list:
    """Return check setext headings."""
    errors = []
    for idx, line in enumerate(lines):
        if not flags[idx]:
            continue
        if not SETEXT_RE.match(line):
            continue
        prev_idx = _prev_non_empty(lines, flags, idx - 1)
        prev_line = lines[prev_idx] if prev_idx is not None else ''
        if prev_line.strip():
            errors.append(f'{rel_path}:{idx + 1} setext headings are not allowed')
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
        if (
            '|' in line
            and idx + 1 < len(lines)
            and flags[idx + 1]
            and TABLE_SEP_RE.match(lines[idx + 1])
        ):
            header_cells = _split_table_cells(line)
            col_count = len(header_cells)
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
                row_cells = _split_table_cells(row_line)
                if len(row_cells) != col_count:
                    errors.append(
                        f'{rel_path}:{row_idx + 1} table columns {len(row_cells)} != {col_count}'
                    )
                row_idx += 1
            idx = row_idx
            continue
        idx += 1
    return errors


def _check_file(path: Path, rel_path: str) -> list:
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    errors = []
    flags = _content_flags(lines)

    errors.extend(_check_thematic_breaks(lines, flags, rel_path))
    errors.extend(_check_heading_hierarchy(lines, flags, rel_path))
    errors.extend(_check_setext_headings(lines, flags, rel_path))
    errors.extend(_check_tables(lines, flags, rel_path))

    return errors


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
