"""Fail if UTF-8 BOM markers or CRLF line endings are present in source files."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
from pathlib import Path
from typing import Iterable
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


EXCLUDED_PARTS = DEFAULT_SKIP_PARTS

CACHE_ENV = 'DI_EFFECT_BOM_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_BOM_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/bom.json')

TEXT_SUFFIXES = {
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.txt',
    '.toml',
    '.yaml',
    '.yml',
    '.json',
    '.cfg',
    '.ini',
    '.sh',
    '.bat',
    '.ps1',
}

# ============================================================================
# Helpers
# ============================================================================


def _should_scan(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    for path in iter_paths_by_glob(root, ['*'], skip_parts=EXCLUDED_PARTS):
        if not _should_scan(path):
            continue
        yield path


def _scan_file(path: Path) -> Tuple[bool, bool]:
    try:
        data = path.read_bytes()
    except OSError:
        return False, False
    return data.startswith(b'\xef\xbb\xbf'), b'\r\n' in data


def _resolve_cache_enabled() -> bool:
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path) -> Path:
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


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


def _compute_fingerprint(paths: Iterable[Path]) -> str:
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    for path in sorted(paths):
        try:
            stat = path.stat()
        except OSError:
            continue
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def _print_offenders(title: str, offenders: Iterable[Path]) -> None:
    emit_line(title)
    for path in offenders:
        emit_line(f'- {path}')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    root = repo_root()
    paths = list(_iter_scan_paths(root))
    cache_enabled = _resolve_cache_enabled()
    cache_path = _resolve_cache_path(root) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    if cache_enabled and cache_entries is not None:
        fingerprint = _compute_fingerprint(paths)
        cached = cache_entries.get('bom', {})
        if cached.get('fingerprint') == fingerprint:
            emit_line('BOM/line ending cache hit; skipping.')
            return 0

    offenders = []
    crlf_offenders = []
    for path in paths:
        has_bom, has_crlf = _scan_file(path)
        if has_bom:
            offenders.append(path.relative_to(root))
        if has_crlf:
            crlf_offenders.append(path.relative_to(root))

    failed = False
    if offenders:
        failed = True
        _print_offenders('UTF-8 BOM markers detected:', offenders)
    if crlf_offenders:
        failed = True
        _print_offenders('CRLF line endings detected:', crlf_offenders)
    if failed:
        return 1

    emit_line('BOM/line ending check passed.')
    if cache_enabled and cache_entries is not None:
        cache_entries['bom'] = {'fingerprint': _compute_fingerprint(paths)}
        _save_cache(cache_path, cache_entries)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
