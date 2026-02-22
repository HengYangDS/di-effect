"""Configuration source protocols.

Responsibility: Define config source contracts so behavior stays consistent.
Usage: Implement for custom config sources.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional
from typing import Type

from typing_extensions import Protocol

from di_effect_stdlib.config.sources.candidates import ConfigCandidate

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ConfigSource',
]

# ============================================================================
# Protocols
# ============================================================================


class ConfigSource(Protocol):
    """Strategy interface for configuration resolution."""

    def get(
        self,
        name: str,
        owner: Type[Any],
        overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        """Return a candidate value or None if not available.

        Args:
            name: Field name to resolve.
            owner: Config class providing defaults.
            overrides: Override mapping for the resolution.

        Returns:
            ConfigCandidate when a value is available, otherwise None.
        """
