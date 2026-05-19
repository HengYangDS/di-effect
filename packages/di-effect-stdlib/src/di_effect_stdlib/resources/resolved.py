"""Resolved resource contracts.

Responsibility: Define immutable resolved-resource payloads returned by resolvers.
Usage: Import when serializing or asserting resolved resource metadata.
Boundary: Data contract only; no resolution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_foundation.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResolvedResource:
    """Resolved resource metadata."""

    value: str
    path: Path
    source: str
    uri: str | None = None
    cid: str | None = None
    pack: str | None = None
    type: str | None = None
    version: str | None = None
    dialect: str | None = None
