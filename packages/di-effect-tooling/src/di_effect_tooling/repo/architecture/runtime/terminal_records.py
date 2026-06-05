"""Terminal architecture IR record types.

Responsibility: define immutable record classes for terminal IR families.
Usage: import concrete records from terminal architecture contract builders and tests.
Boundary: IR record shape only; no default registry, validation, filesystem, or provider behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class TerminalIRFamily:
    """One terminal IR family in the dual-rail kernel taxonomy."""

    family_id: str
    rail: str
    owns: str
    allowed_backends: tuple[str, ...] = field(factory=tuple, converter=tuple)
    forbidden_ownership: tuple[str, ...] = field(factory=tuple, converter=tuple)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly IR-family projection."""
        return {
            'family_id': self.family_id,
            'rail': self.rail,
            'owns': self.owns,
            'allowed_backends': list(self.allowed_backends),
            'forbidden_ownership': list(self.forbidden_ownership),
        }
