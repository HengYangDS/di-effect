"""Mapping configuration source.

Responsibility: Resolve configuration from mapping layers so resolution stays consistent.
Usage: Use when applying mapping-based layers.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Type

from di_effect_compat.attrs import frozen
from di_effect_stdlib.config.sources.candidates import ConfigCandidate

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MappingSource',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class MappingSource:
    """Resolve from a provided mapping (used for config file layers)."""

    mapping: Mapping[str, Any]
    source: str = 'mapping'

    def get(
        self,
        name: str,
        _owner: Type[Any],
        _overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        """Resolve a config candidate from a mapping layer.

        Args:
            name: Field name to resolve.
            _owner: Config class (unused).
            _overrides: Override mapping (unused).

        Returns:
            ConfigCandidate when the mapping contains the key, otherwise None.
        """
        if name in self.mapping:
            return ConfigCandidate(self.mapping[name], self.source)
        return None
