"""Runtime token digest primitives.

Responsibility: Provide deterministic byte, text, and token hashing helpers.
Usage: Import directly from runtime callers that need non-filesystem cache fingerprints.
Boundary: Pure hashing only; no filesystem access, cache persistence, or policy logic.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from typing import Iterable
from typing import Optional
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


def digest_bytes(data: bytes) -> str:
    """Return a SHA256 digest for bytes."""
    return hashlib.sha256(data).hexdigest()


def digest_chunks(chunks: Iterable[bytes]) -> str:
    """Return a SHA256 digest for byte chunks."""
    digest = hashlib.sha256()
    for chunk in chunks:
        digest.update(chunk)
    return digest.hexdigest()


def digest_text(text: str, *, encoding: str = 'utf-8') -> str:
    """Return a SHA256 digest for text encoded with a deterministic encoding."""
    return digest_bytes(text.encode(encoding))


def digest_tokens(tokens: Iterable[object], *, separator: str = '\n') -> str:
    """Return a SHA256 digest for normalized token values."""
    return digest_text(separator.join(_normalize_tokens(tokens)))


def fingerprint_tokens(tokens: Iterable[object], *, separator: str = '\n') -> Optional[str]:
    """Return a SHA256 digest, or ``None`` when no fingerprint input exists."""
    normalized = _normalize_tokens(tokens)
    if not normalized:
        return None
    return digest_tokens(normalized, separator=separator)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_tokens(tokens: Iterable[object]) -> Tuple[str, ...]:
    """Normalize fingerprint token values."""
    return tuple(str(token) for token in tokens)
