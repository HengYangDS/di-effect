"""Tooling core-authority policy aggregate model."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLane,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLaneRoot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.core import (
    ToolingCoreFamily,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ToolingCoreAuthorityPolicy:
    """One loaded tooling core-authority policy."""

    scan_roots: Tuple[Path, ...] = field(factory=tuple, converter=tuple)
    scan_suffixes: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    minimum_python_files: int = 1
    migration_inventory_review_window_days: int = 30
    authority_roots: Tuple[ToolingCoreAuthorityLaneRoot, ...] = field(
        factory=tuple, converter=tuple
    )
    core_families: Tuple[ToolingCoreFamily, ...] = field(factory=tuple, converter=tuple)
    lanes: Tuple[ToolingCoreAuthorityLane, ...] = field(factory=tuple, converter=tuple)
    guidance_hint: str = ''
