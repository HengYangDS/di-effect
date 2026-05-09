"""Policy fingerprinting utilities.

Responsibility: Provide stable fingerprinting for policy cache preflight checks.
Usage: Imported by policy execution and preflight cache modules.
Boundary: Filesystem and hashing only; no policy-specific semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Optional
from typing import Sequence

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem import file_content_digest
from di_effect_core.runtime.fingerprints.filesystem import path_stat_fingerprint
from di_effect_core.runtime.fingerprints.filesystem import resolve_fingerprint_path

# ============================================================================
# Public API
# ============================================================================


def compute_cache_key(paths: Sequence[Path]) -> str:
    """Return a stable cache key for a sequence of paths."""
    normalized = sorted(resolve_fingerprint_path(path).as_posix() for path in paths)
    return digest_tokens(normalized)


def compute_path_fingerprint(paths: Iterable[Path]) -> Optional[str]:
    """Return a stable fingerprint for a set of file paths based on mtime and size."""
    return path_stat_fingerprint(sorted(paths))


def compute_path_content_fingerprint(paths: Iterable[Path]) -> Optional[str]:
    """Return a stable fingerprint for a set of file paths based on file contents."""
    normalized = sorted(resolve_fingerprint_path(path) for path in paths)
    if not normalized:
        return None
    tokens = []
    for path in normalized:
        digest = file_content_digest(path)
        if digest is None:
            return None
        tokens.append(f'{path.as_posix()}:{digest}')
    return digest_tokens(tokens)
