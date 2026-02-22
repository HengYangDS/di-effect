"""Environment configuration source.

Responsibility: Resolve configuration from environment variables so resolution stays consistent.
Usage: Use when environment variables are enabled.
Boundary: No registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Optional
from typing import Type

import di_effect_core.config.env as env_module
from di_effect_compat.attrs import frozen
from di_effect_stdlib.config.sources.candidates import ConfigCandidate

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EnvironmentSource',
]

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
        _owner: Type[Any],
        _overrides: Dict[str, Any],
    ) -> Optional[ConfigCandidate]:
        """Resolve a config candidate from environment variables.

        Args:
            name: Field name to resolve.
            _owner: Config class (unused).
            _overrides: Override mapping (unused).

        Returns:
            ConfigCandidate when present in the environment, otherwise None.
        """
        raw_env = env_module.get_env_raw(name, case_insensitive=self.case_insensitive)
        if raw_env is None:
            return None
        return ConfigCandidate(raw_env, 'environment')
