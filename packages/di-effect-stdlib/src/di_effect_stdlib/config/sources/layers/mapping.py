"""Mapping configuration source.

Responsibility: Resolve configuration from mapping layers so resolution stays consistent.
Usage: Use when applying mapping-based layers.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Any

from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.config.sources.contracts.candidates import ConfigCandidate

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
        _owner: type[Any],
        _overrides: dict[str, Any],
    ) -> ConfigCandidate | None:
        """Resolve a config candidate from a mapping layer."""
        if name in self.mapping:
            return ConfigCandidate(self.mapping[name], self.source)
        return None
