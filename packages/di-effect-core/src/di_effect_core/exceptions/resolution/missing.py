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

from di_effect_core.exceptions.foundation.base import Error
from di_effect_core.exceptions.foundation.context import build_error_context
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display

# ============================================================================
# Exceptions
# ============================================================================


class DependencyNotFoundError(Error):
    """Dependency missing from registry with suggestions."""

    default_code = 'DI-REG-001'

    def __init__(
        self,
        dep_key: DepKey,
        path: Sequence[DepKey],
        registry_keys: Iterable[DepKey],
        registry_version: int,
        scope: Optional[str] = None,
    ) -> None:
        """Initialize a missing dependency error."""
        suggestions = self._suggest(dep_key, registry_keys)
        msg = f'Cannot resolve: {key_display(dep_key)}'
        if suggestions:
            msg += '\n\nDid you mean?\n  ' + '\n  '.join(suggestions)

        super().__init__(
            msg,
            **build_error_context(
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
        """Return close-match suggestions for a missing dependency key."""
        names = [key_display(key) for key in registry_keys]
        return difflib.get_close_matches(key_display(dep_key), names, n=3)
