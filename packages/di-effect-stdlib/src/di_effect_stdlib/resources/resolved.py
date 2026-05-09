"""Resolved resource contracts.

Responsibility: Define immutable resolved-resource payloads returned by resolvers.
Usage: Import when serializing or asserting resolved resource metadata.
Boundary: Data contract only; no resolution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import di_effect_compat.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResolvedResource:
    """Resolved resource metadata."""

    value: str
    path: Path
    source: str
    uri: Optional[str] = None
    cid: Optional[str] = None
    pack: Optional[str] = None
    type: Optional[str] = None
    version: Optional[str] = None
    dialect: Optional[str] = None
