"""Tool-stack CLI model types.

Responsibility: define resolved compose variants and stack command records.
Usage: import from sibling stacks resolution and reporting helpers.
Boundary: type declarations only; no registry access, reporting, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ComposeVariant:
    """Resolved compose variant for one stack."""

    name: str
    path: str
    project_name: str


@frozen
class StackCommand:
    """Resolved stack command."""

    stack: str
    action: str
    launcher: str
    variant: str | None
    argv: tuple[str, ...]
