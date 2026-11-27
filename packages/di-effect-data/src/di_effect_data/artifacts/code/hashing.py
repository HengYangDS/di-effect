"""Code artifact hash helpers.

Responsibility: compute and validate stable content hashes for code artifacts.
Usage: import from this module when code artifact hashing is needed.
Boundary: hashing and resource-path resolution only; no registry state or JSON IO.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Types and Constants
# ============================================================================

HASH_PREFIX = "sha256:"

# ============================================================================
# Public API
# ============================================================================


def compute_hash_bytes(data: bytes) -> str:
    """Compute a sha256 hash string for raw bytes."""
    digest = hashlib.sha256(data).hexdigest()
    return f"{HASH_PREFIX}{digest}"


def compute_hash_text(text: str) -> str:
    """Compute a sha256 hash string for text input."""
    return compute_hash_bytes(text.encode("utf-8"))


def compute_hash_path(path: str) -> str:
    """Compute a sha256 hash string for a file on disk or resource URI."""
    path = normalize_non_empty_str(path, field="path")
    resolved = resolve_resource_path(path)
    payload = Path(resolved).read_bytes()
    return compute_hash_bytes(payload)


def is_valid_hash(value: object) -> bool:
    """Return True when value looks like a sha256 digest string."""
    if not isinstance(value, str):
        return False
    return value.startswith(HASH_PREFIX) and len(value) > len(HASH_PREFIX)
