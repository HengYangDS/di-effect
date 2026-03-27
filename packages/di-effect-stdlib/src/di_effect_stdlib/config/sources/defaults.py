"""Default configuration source.

Responsibility: Resolve configuration from class-level defaults so resolution stays consistent.
Usage: Use as the lowest-priority source.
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
    'DefaultSource',
]

# ============================================================================
# Public API
# ============================================================================


class DefaultSource:
    """Resolve from class-level defaults."""

    def get(
        self,
        name: str,
        owner: Type[Any],
        _overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        """Resolve a config candidate from class defaults.

        Args:
            name (str): Field name to resolve.
            owner (Type[Any]): Config class containing defaults.
            _overrides (Dict[str, Any]): Override mapping, unused by this source.

        Returns:
            Optional[ConfigCandidate]: ConfigCandidate when a default exists, otherwise None.
        """
        if hasattr(owner, name):
            return ConfigCandidate(getattr(owner, name), 'default')
        return None
