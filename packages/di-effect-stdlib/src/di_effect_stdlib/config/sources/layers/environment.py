"""Environment configuration source.

Responsibility: Resolve configuration from environment variables so resolution stays consistent.
Usage: Use when environment variables are enabled.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

import di_effect_core.config.env as env_module
from di_effect_foundation.runtime.attrs import frozen
from di_effect_stdlib.config.sources.contracts.candidates import ConfigCandidate

# ============================================================================
# Public API
# ============================================================================


@frozen
class EnvironmentSource:
    """Resolve from environment variables."""

    case_insensitive: bool = True

    def get(
        self,
        name: str,
        _owner: type[Any],
        _overrides: dict[str, Any],
    ) -> ConfigCandidate | None:
        """Resolve a config candidate from environment variables."""
        raw_env = env_module.get_env_raw(name, case_insensitive=self.case_insensitive)
        if raw_env is None:
            return None
        return ConfigCandidate(raw_env, 'environment')
