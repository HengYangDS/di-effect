"""Resource URI model.

Responsibility: Define the normalized structured representation for resource URIs.
Usage: Imported by resource path and resolver helpers.
Boundary: No filesystem IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResourceUri:
    """Parsed resource URI."""

    raw: str
    org: str
    pack: str
    type: str
    scope: str
    name: str
    domain: Tuple[str, ...] = ()
    version: Optional[str] = None
    dialect: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize parsed URI components."""
        object.__setattr__(self, 'raw', normalize_non_empty_str(self.raw, field='uri'))
        object.__setattr__(self, 'org', normalize_non_empty_str(self.org, field='org'))
        object.__setattr__(self, 'pack', normalize_non_empty_str(self.pack, field='pack'))
        object.__setattr__(self, 'type', normalize_non_empty_str(self.type, field='type'))
        object.__setattr__(self, 'scope', normalize_non_empty_str(self.scope, field='scope'))
        object.__setattr__(self, 'name', normalize_non_empty_str(self.name, field='name'))
        if self.version is not None:
            object.__setattr__(
                self,
                'version',
                normalize_non_empty_str(self.version, field='version'),
            )
        if self.dialect is not None:
            object.__setattr__(
                self,
                'dialect',
                normalize_non_empty_str(self.dialect, field='dialect'),
            )
