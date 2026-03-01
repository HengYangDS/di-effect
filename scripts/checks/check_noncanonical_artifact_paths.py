"""Fail if non-canonical artifact paths appear in docs."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
from pathlib import Path
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


NONCANONICAL_MARKERS = (
    'var/artifacts/evidence',
    'var/e2e-artifacts',
    'var/airflow-artifacts',
)
CACHE_ENV = 'DI_EFFECT_ARTIFACT_PATHS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_ARTIFACT_PATHS_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/artifact_path_markers.json')

# ============================================================================
# Helpers
# ============================================================================


def _resolve_cache_enabled() -> bool:
    """Return True when cache usage is enabled via environment."""
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path) -> Path:
    """Resolve the cache file path.

    Args:
        root: Repository root.

    Returns:
        Absolute cache file path.
    """
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


def _cache_key() -> str:
    """Return the cache key for artifact marker entries."""
    return 'artifact_path_markers'


def _load_cache(path: Path) -> dict:
    """Load cached entries from disk.

    Args:
        path: Cache file path.

    Returns:
        Cache entries dict (empty when missing or invalid).
    """
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    if payload.get('version') != CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cache(path: Path, entries: dict) -> None:
    """Write cache entries to disk.

    Args:
        path: Cache file path.
        entries: Cache entry mapping to persist.
    """
    payload = {'version': CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _append_stat_tokens(tokens: list, paths: list) -> bool:
    """Append file stat tokens for cache fingerprinting.

    Args:
        tokens: Token list to append to.
        paths: Paths to include in the fingerprint.

    Returns:
        True when all stats were read successfully.
    """
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _compute_fingerprint(root: Path, docs_root: Path) -> Optional[str]:
    """Compute a fingerprint of the docs inputs for cache validation.

    Args:
        root: Repository root.
        docs_root: Root directory containing docs.

    Returns:
        SHA-256 fingerprint string, or None when unable to compute.
    """
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    if not _append_stat_tokens(tokens, [Path(__file__).resolve()]):
        return None
    doc_paths = resolve_doc_paths(docs_root, repo_root=root)
    if doc_paths and not _append_stat_tokens(tokens, sorted(doc_paths)):
        return None
    if not doc_paths:
        tokens.append('docs:none')
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


# ============================================================================
# Main
# ============================================================================


def main() -> int:  # noqa: C901
    """Run the non-canonical artifact path check."""
    root = repo_root()
    docs_root = root / 'docs'
    if not docs_root.exists():
        emit_line('docs/ directory not found.')
        return 0
    cache_enabled = _resolve_cache_enabled()
    cache_path = _resolve_cache_path(root) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_entries is not None:
        fingerprint = _compute_fingerprint(root, docs_root)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_line('Non-canonical artifact path cache hit; skipping.')
                return 0

    offenders = []
    for path in resolve_doc_paths(docs_root, repo_root=root):
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines, 1):
            for marker in NONCANONICAL_MARKERS:
                if marker in line:
                    rel = path.relative_to(root)
                    offenders.append(f"{rel}:{idx} contains non-canonical path '{marker}'")
                    break

    if offenders:
        emit_line('Non-canonical artifact paths detected:')
        for item in offenders:
            emit_line(f'- {item}')
        emit_line('Use var/evidence and var/artifacts/e2e/* instead.')
        return 1

    if cache_entries is not None and cache_path is not None and fingerprint:
        cache_entries[_cache_key()] = {'fingerprint': fingerprint}
        _save_cache(cache_path, cache_entries)
    emit_line('Non-canonical artifact path check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
