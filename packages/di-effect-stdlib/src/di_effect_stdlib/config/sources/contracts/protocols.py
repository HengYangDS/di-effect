"""Configuration source protocols.

Responsibility: Define config source contracts so behavior stays consistent.
Usage: Implement for custom config sources.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Protocol

from di_effect_stdlib.config.sources.contracts.candidates import ConfigCandidate

# ============================================================================
# Protocols
# ============================================================================


class ConfigSource(Protocol):
    """Strategy interface for configuration resolution."""

    def get(
        self,
        name: str,
        owner: type[Any],
        overrides: dict[str, Any],
    ) -> ConfigCandidate | None:
        """Return a candidate value or None if not available."""
