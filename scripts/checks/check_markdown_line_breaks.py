"""Fail if disallowed Markdown line-breaks or metadata formatting are used."""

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

CACHE_ENV = 'DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MARKDOWN_LINE_BREAKS_CACHE_PATH'
CACHE_VERSION = 2
DEFAULT_CACHE_PATH = Path('var/cache/markdown_line_breaks.json')


FENCE_RE = re.compile(r'^\s*([`~]{3,})(.*)$')
BOLD_LABEL_RE = re.compile(r'^\*\*[^*]+\*\*:\s+\S')
COMPACT_BOLD_LABEL_RE = re.compile(r'\*\*[^*]+\*\*:\s+\S')
PLAIN_LABEL_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9 /._-]{0,60}:\s+\S')
LIST_ITEM_RE = re.compile(r'^(?:[-*+]\s+|\d+\.\s+)')
MIN_BREAK_LEN = 3
SSOT_PARTS_MIN = 2
MIN_COMPACT_BOLD_LABELS = 3
_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)

app = typer.Typer(
    help='Fail if disallowed Markdown line-breaks or metadata formatting are used.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    cache: Optional[bool] = typer.Option(
        None,
        '--cache/--no-cache',
        help='Use cache to skip markdown line-break checks when inputs are unchanged.',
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
    """Run the markdown line-break checker."""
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
    offenders = []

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
            emit_line('Markdown line-break cache hit; skipping.')
            return 0

    for path in candidates:
        rel_path_obj = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        lines = text.splitlines()
        rel_path = str(rel_path_obj)
        if _is_ssot_path(rel_path_obj):
            offenders.extend(_check_metadata_block(lines, rel_path))
        offenders.extend(_scan_line_rules(lines, rel_path))

    if offenders:
        emit_line('Markdown line-break or metadata issues detected:')
        for item in offenders:
            emit_line(f'- {item}')
        emit_line(
            'Use bullet lists for metadata, avoid trailing backslashes, and split compact multi-metric lines.'
        )
        return 1

    if cache_enabled and cache_entries is not None and fingerprint:
        _update_cache(cache_path, cache_entries, fingerprint)
    emit_line('Markdown line-break and metadata check passed.')
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled(value: Optional[bool]) -> bool:
    """Resolve cache enablement from CLI/env defaults."""
    if value is not None:
        return value
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path, value: Optional[str]) -> Path:
    """Resolve the cache path from CLI/env defaults."""
    if value:
        return Path(value).expanduser().resolve()
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


def _cache_key() -> str:
    """Return the cache entry key for this check."""
    return 'markdown_line_breaks'


def _load_cache(path: Path) -> dict:
    """Load cache entries from disk."""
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
    """Persist cache entries to disk."""
    payload = {'version': CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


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
    """Return a fingerprint token for this script or None on error."""
    try:
        stat = Path(__file__).resolve().stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(Path(__file__).resolve().as_posix(), stat.st_mtime_ns, stat.st_size)


def _compute_fingerprint(paths: List[Path], root: Path) -> Optional[str]:
    """Compute a fingerprint for inputs and this script."""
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


def _strip_inline_code(line: str) -> str:
    """Remove inline code spans from a line."""
    result = []
    idx = 0
    inline_fence = None
    length = len(line)
    while idx < length:
        if line[idx] == '`':
            fence_len = 1
            while idx + fence_len < length and line[idx + fence_len] == '`':
                fence_len += 1
            if inline_fence is None:
                inline_fence = fence_len
            elif fence_len == inline_fence:
                inline_fence = None
            idx += fence_len
            continue
        if inline_fence is None:
            result.append(line[idx])
        idx += 1
    return ''.join(result)


def _thematic_break_marker(line: str) -> Optional[str]:
    """Return the thematic-break marker or None."""
    stripped = line.strip()
    if not stripped:
        return None
    condensed = ''.join(ch for ch in stripped if not ch.isspace())
    if len(condensed) < MIN_BREAK_LEN:
        return None
    marker = condensed[0]
    if marker not in {'-', '*', '_'}:
        return None
    if all(ch == marker for ch in condensed):
        return marker
    return None


def _is_thematic_break(line: str) -> bool:
    """Return True when the line is a thematic break."""
    return _thematic_break_marker(line) is not None


def _is_metadata_candidate(line: str) -> bool:
    """Return True when a line looks like metadata."""
    stripped = line.lstrip()
    if stripped.startswith(('-', '*', '+')):
        stripped = stripped[1:].lstrip()
    return bool(BOLD_LABEL_RE.match(stripped) or PLAIN_LABEL_RE.match(stripped))


def _find_h1_index(lines: list) -> Optional[int]:
    """Find h1 index."""
    for idx, line in enumerate(lines):
        if line.startswith('# '):
            return idx
    return None


def _metadata_start_index(lines: list, h1_index: int) -> Optional[int]:
    """Return metadata start index."""
    idx = h1_index + 1
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return None
    return idx


def _metadata_block_terminator(stripped: str) -> bool:
    """Return metadata block terminator."""
    if not stripped:
        return True
    if stripped.startswith(('##', '>')):
        return True
    return _thematic_break_marker(stripped) is not None


def _check_metadata_block(lines: list, rel_path: str) -> list:
    """Validate the metadata block and return error strings."""
    errors = []
    h1_index = _find_h1_index(lines)
    if h1_index is None:
        return errors

    idx = _metadata_start_index(lines, h1_index)
    if idx is None:
        return errors
    if not _is_metadata_candidate(lines[idx]):
        return errors

    while idx < len(lines):
        line = lines[idx]
        stripped = line.lstrip()
        if _metadata_block_terminator(stripped):
            break
        if not _is_metadata_candidate(line):
            break
        if not stripped.startswith('- '):
            errors.append(f"{rel_path}:{idx + 1} metadata entry must use '-' bullet list")
        idx += 1
    return errors


def _is_ssot_path(rel_path_obj: Path) -> bool:
    """Return whether ssot path."""
    return (
        len(rel_path_obj.parts) >= SSOT_PARTS_MIN
        and rel_path_obj.parts[0] == 'docs'
        and rel_path_obj.parts[1] == 'ssot'
    )


def _update_fence_state(
    line: str,
    fence: Optional[str],
    fence_len: int,
) -> tuple:
    """Return updated fence state for fenced code blocks."""
    fence_match = FENCE_RE.match(line)
    if not fence_match:
        return fence, fence_len, False
    fence_chars = fence_match.group(1)
    if fence is None:
        return fence_chars[0], len(fence_chars), True
    if fence_chars[0] == fence and len(fence_chars) >= fence_len:
        return None, 0, True
    return fence, fence_len, True


def _update_frontmatter_state(
    line_no: int,
    stripped: str,
    in_frontmatter: bool,
) -> Tuple[bool, bool]:
    """Return updated frontmatter state and whether to skip the line."""
    if line_no == 1 and stripped == '---':
        return True, True
    if in_frontmatter:
        if stripped == '---':
            return False, True
        return True, True
    return in_frontmatter, False


def _check_inline_breaks(stripped_line: str, rel_path: str, line_no: int) -> list:
    """Return inline backslash line-break errors."""
    offenders = []
    if stripped_line.rstrip().endswith('\\'):
        offenders.append(f'{rel_path}:{line_no} ends with a backslash')
    offenders.extend(_check_compact_metric_line(stripped_line, rel_path, line_no))
    return offenders


def _check_compact_metric_line(stripped_line: str, rel_path: str, line_no: int) -> list:
    """Return errors for compact metric lines that pack too many labels."""
    offenders = []
    cleaned = stripped_line.strip()
    if not cleaned:
        return offenders
    if cleaned.startswith(('#', '>')):
        return offenders
    if '|' in cleaned:
        return offenders
    if LIST_ITEM_RE.match(cleaned):
        return offenders
    labels = list(COMPACT_BOLD_LABEL_RE.finditer(cleaned))
    if len(labels) < MIN_COMPACT_BOLD_LABELS:
        return offenders
    offenders.append(
        '{0}:{1} packs {2} bold metric labels on one line; split into bullet lines'.format(
            rel_path, line_no, len(labels)
        )
    )
    return offenders


def _scan_line_rules(lines: list, rel_path: str) -> list:
    """Scan for disallowed line-breaks and return errors."""
    offenders = []
    fence = None
    fence_len = 0
    in_frontmatter = False

    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        in_frontmatter, skip_line = _update_frontmatter_state(line_no, stripped, in_frontmatter)
        if skip_line:
            continue

        fence, fence_len, is_fence = _update_fence_state(line, fence, fence_len)
        if is_fence or fence is not None:
            continue

        stripped_line = _strip_inline_code(line)
        offenders.extend(_check_inline_breaks(stripped_line, rel_path, line_no))
    return offenders


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
