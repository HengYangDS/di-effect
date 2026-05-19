"""Override configuration source.

Responsibility: Resolve configuration from explicit overrides so resolution stays consistent.
Usage: Use as the highest-priority source.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_stdlib.config.sources.contracts.candidates import ConfigCandidate

# ============================================================================
# Public API
# ============================================================================


class OverrideSource:
    """Resolve from explicit overrides (highest priority)."""

    def get(
        self,
        name: str,
        _owner: type[Any],
        overrides: dict[str, Any],
    ) -> ConfigCandidate | None:
        """Resolve a config candidate from overrides."""
        if name in overrides:
            return ConfigCandidate(overrides[name], 'overrides')
        return None
