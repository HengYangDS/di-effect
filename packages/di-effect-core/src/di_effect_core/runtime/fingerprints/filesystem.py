"""Filesystem fingerprint primitives.

Responsibility: Provide deterministic filesystem stat and content fingerprint helpers.
Usage: Import directly from runtime callers that need file or path fingerprints.
Boundary: Pure local filesystem metadata and content hashing only; no cache persistence or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_core.runtime.fingerprints.content import digest_chunks
from di_effect_core.runtime.fingerprints.content import fingerprint_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_WINDOWS_LONG_PATH_THRESHOLD = 248

# ============================================================================
# Public API
# ============================================================================


def path_stat_token(path: Path, *, label: Optional[str] = None) -> Optional[str]:
    """Return one deterministic stat token for a path, or ``None`` when unavailable."""
    resolved = resolve_fingerprint_path(path)
    try:
        stat = resolved.stat()
    except OSError:
        return None
    token = f'{resolved.as_posix()}:{stat.st_mtime_ns}:{stat.st_size}'
    if label:
        return f'{label}:{token}'
    return token


def path_stat_tokens(
    paths: Iterable[Path],
    *,
    label: Optional[str] = None,
) -> Optional[Tuple[str, ...]]:
    """Return stat tokens for every path, or ``None`` when any path is unavailable."""
    tokens = []
    for path in paths:
        token = path_stat_token(path, label=label)
        if token is None:
            return None
        tokens.append(token)
    return tuple(tokens)


def append_path_stat_tokens(
    tokens: List[str],
    paths: Iterable[Path],
    *,
    label: Optional[str] = None,
) -> bool:
    """Append stat tokens to a token list, returning ``False`` when any path is unavailable."""
    stat_tokens = path_stat_tokens(paths, label=label)
    if stat_tokens is None:
        return False
    tokens.extend(stat_tokens)
    return True


def path_stat_fingerprint(
    paths: Iterable[Path],
    *,
    label: Optional[str] = None,
) -> Optional[str]:
    """Return a fingerprint for path stat tokens, or ``None`` when unavailable."""
    tokens = path_stat_tokens(paths, label=label)
    if tokens is None:
        return None
    return fingerprint_tokens(tokens)


def file_content_digest(path: Path, *, chunk_size: int = 1024 * 1024) -> Optional[str]:
    """Return a SHA256 digest for file contents, or ``None`` when the file cannot be read."""
    try:
        with path.open('rb') as handle:
            digest = digest_chunks(iter(lambda: handle.read(chunk_size), b''))
    except OSError:
        return None
    return digest


def file_content_digests(paths: Iterable[Path]) -> Optional[Dict[str, str]]:
    """Return content digests keyed by path, or ``None`` when any file cannot be read."""
    digests: Dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            return None
        digest = file_content_digest(path)
        if digest is None:
            return None
        digests[path.as_posix()] = digest
    return digests


def resolve_fingerprint_path(path: Path) -> Path:
    """Resolve a path for fingerprinting, including Windows long-path normalization."""
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    if os.name != 'nt':
        return resolved
    return _normalize_windows_long_path(resolved)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_windows_long_path(path: Path) -> Path:
    """Return a Windows long-path-safe path where needed."""
    path_str = str(path)
    if path_str.startswith('\\\\?\\'):
        return path
    if len(path_str) < _WINDOWS_LONG_PATH_THRESHOLD:
        return path
    if path_str.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + path_str.lstrip('\\'))
    return Path('\\\\?\\' + path_str)
