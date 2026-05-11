"""Cutover rollout gate rule models.

Responsibility: hold small declarative gate-rule values for cutover projection.
Usage: import CutoverGateRule from cutover rule assembly code.
Boundary: data carrier only; rule evaluation stays with projection/runtime owners.
"""

# ============================================================================
# Public API
# ============================================================================


class CutoverGateRule:
    """Declarative cutover gate rule."""

    def __init__(self, label: str, enabled: bool = True) -> None:
        """Initialize one cutover gate rule."""
        self.label = str(label or '').strip()
        self.enabled = bool(enabled)
