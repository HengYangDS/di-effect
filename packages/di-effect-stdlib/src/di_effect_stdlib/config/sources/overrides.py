"""Override configuration source.

Responsibility: Resolve configuration from explicit overrides so resolution stays consistent.
Usage: Use as the highest-priority source.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional
from typing import Type

from di_effect_stdlib.config.sources.candidates import ConfigCandidate

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OverrideSource',
]

# ============================================================================
# Public API
# ============================================================================


class OverrideSource:
    """Resolve from explicit overrides (highest priority)."""

    def get(
        self,
        name: str,
        _owner: Type[Any],
        overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        """Resolve a config candidate from overrides.

        Args:
            name (str): Field name to resolve.
            _owner (Type[Any]): Config class, unused by this source.
            overrides (Dict[str, Any]): Override mapping.

        Returns:
            Optional[ConfigCandidate]: ConfigCandidate when an override exists, otherwise None.
        """
        if name in overrides:
            return ConfigCandidate(overrides[name], 'overrides')
        return None
