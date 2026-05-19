"""Tooling core-authority lane models."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    _DISCOVERY_ROOT_ONLY,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolingCoreAuthorityLaneRoot:
    """One governed authority root that yields tooling runtime lanes."""

    path: Path
    discovery: str = _DISCOVERY_ROOT_ONLY


@frozen
class ToolingCoreAuthorityLane:
    """One governed runtime-heavy tooling lane."""

    path: Path
    owner: str
    status: str
    reason: str
    required_core_families: tuple[str, ...] = field(factory=tuple, converter=tuple)
    review_by: date | None = None
    guidance: str = ''
