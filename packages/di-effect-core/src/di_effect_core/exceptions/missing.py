"""Missing dependency error.

Responsibility: Define errors for missing registry entries so failures stay explicit.
Usage: Raise when a dependency is absent from registry.
Boundary: No logging or formatting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

import difflib
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_core.exceptions._shared import _build_context
from di_effect_core.exceptions.base import Error
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display

# ============================================================================
# Exports
# ============================================================================

__all__ = ['DependencyNotFoundError']

# ============================================================================
# Public API
# ============================================================================


class DependencyNotFoundError(Error):
    """Dependency missing from registry with suggestions.

    Attributes:
        default_code: Default structured error code for missing dependencies.
    """

    default_code = 'DI-REG-001'

    def __init__(
        self,
        dep_key: DepKey,
        path: Sequence[DepKey],
        registry_keys: Iterable[DepKey],
        registry_version: int,
        scope: Optional[str] = None,
    ) -> None:
        """Initialize a missing dependency error.

        Args:
            dep_key (DepKey): Dependency key that was not found.
            path (Sequence[DepKey]): Dependency resolution path.
            registry_keys (Iterable[DepKey]): Keys registered in the registry.
            registry_version (int): Registry version identifier.
            scope (Optional[str]): Optional scope name.
        """
        suggestions = self._suggest(dep_key, registry_keys)
        msg = f'Cannot resolve: {key_display(dep_key)}'
        if suggestions:
            msg += '\n\nDid you mean?\n  ' + '\n  '.join(suggestions)

        super().__init__(
            msg,
            **_build_context(
                dep_key=dep_key,
                path=path,
                registry_version=registry_version,
                scope=scope,
                cycle=None,
                suggestions=suggestions,
            ),
        )

    @staticmethod
    def _suggest(dep_key: DepKey, registry_keys: Iterable[DepKey]) -> List[str]:
        """Return close-match suggestions for a missing dependency key.

        Args:
            dep_key (DepKey): Dependency key that could not be resolved.
            registry_keys (Iterable[DepKey]): Registered dependency keys to compare against.

        Returns:
            List[str]: Suggested dependency labels ordered by similarity.
        """
        names = [key_display(key) for key in registry_keys]
        return difflib.get_close_matches(key_display(dep_key), names, n=3)
