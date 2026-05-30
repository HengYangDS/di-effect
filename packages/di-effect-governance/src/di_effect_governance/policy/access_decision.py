"""Access-policy decision model.

Responsibility: Define immutable access-evaluation outcomes.
Usage: Use when returning access decisions from governance policy evaluators.
Boundary: No rule evaluation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

from attrs import frozen

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_governance.policy.access import AccessRule

# ============================================================================
# Public API
# ============================================================================


@frozen
class AccessDecision:
    """Result of an access policy evaluation."""

    allowed: bool
    rule: AccessRule | None = None
    reason: str | None = None
