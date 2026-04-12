"""Policy fingerprinting utilities.

Responsibility: Provide stable fingerprinting for policy cache preflight checks.
Usage: Imported by policy execution and preflight cache modules.
Boundary: Filesystem and hashing only; no policy-specific semantics.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

# ============================================================================
# Helpers
# ============================================================================


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw path on failure.

    Args:
        path (Path): Path to resolve.

    Returns:
        Path: Resolved absolute path.
    """
    try:
        return path.resolve()
    except OSError:
        return path


def compute_cache_key(paths: Sequence[Path]) -> str:
    """Return a stable cache key for a sequence of paths.

    Args:
        paths (Sequence[Path]): Paths to include in the key.

    Returns:
        str: SHA256 hex digest of sorted path strings.
    """
    normalized = sorted(_safe_resolve(path).as_posix() for path in paths)
    return hashlib.sha256('\n'.join(normalized).encode('utf-8')).hexdigest()


def compute_path_fingerprint(paths: Iterable[Path]) -> Optional[str]:
    """Return a stable fingerprint for a set of file paths based on mtime and size.

    Args:
        paths (Iterable[Path]): File paths to fingerprint.

    Returns:
        Optional[str]: SHA256 hex digest of stat tokens, or None if empty.
    """
    tokens: List[str] = []
    for path in sorted(paths):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    if not tokens:
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()
