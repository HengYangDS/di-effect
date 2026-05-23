"""Policy fingerprinting utilities.

Responsibility: Provide stable fingerprinting for policy cache preflight checks.
Usage: Imported by policy execution and preflight cache modules.
Boundary: Filesystem and hashing only; no policy-specific semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_fingerprint
from di_effect_core.runtime.fingerprints.filesystem_paths import fingerprint_path_label

# ============================================================================
# Public API
# ============================================================================


def compute_cache_key(paths: Sequence[Path], *, root: Path | None = None) -> str:
    """Return a stable cache key for a sequence of paths."""
    normalized = sorted(fingerprint_path_label(path, root=root) for path in paths)
    return digest_tokens(normalized)


def compute_path_content_fingerprint(
    paths: Iterable[Path],
    *,
    root: Path | None = None,
) -> str | None:
    """Return a stable fingerprint for a set of file paths based on file contents."""
    return path_content_fingerprint(sorted(paths), root=root)


def compute_repo_path_content_fingerprint(root: Path, paths: Iterable[Path]) -> str | None:
    """Return a checkout-neutral content fingerprint for repo-owned paths."""
    return path_content_fingerprint(sorted(paths), root=root)
