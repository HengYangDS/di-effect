"""CLI inventory entries.

Responsibility: Represent normalized CLI inventory entries.
Usage: Import from CLI inventory builders, checks, and focused tests.
Boundary: Entry records only; discovery and parsing live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class CliEntry:
    """CLI command inventory entry."""

    command: str
    purpose: str
    source: str
    example: str = ''

    def __attrs_post_init__(self) -> None:
        """Normalize the display example after attrs initialization."""
        object.__setattr__(self, 'example', str(self.example or '').strip() or self.command)
