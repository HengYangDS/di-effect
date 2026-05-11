"""Tooling core-authority policy validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    _DISCOVERY_ROOT_ONLY,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLane,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLaneRoot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.policy import (
    ToolingCoreAuthorityPolicy,
)

# ============================================================================
# Public API
# ============================================================================


def validate_policy(policy: ToolingCoreAuthorityPolicy) -> ToolingCoreAuthorityPolicy:
    """Validate cross-field tooling core-authority policy invariants."""
    family_names = frozenset(family.name for family in policy.core_families)
    if not family_names:
        raise ValueError('tooling core authority policy requires at least one core family')
    if not policy.authority_roots:
        raise ValueError('tooling core authority policy requires at least one authority root')
    if not policy.lanes:
        raise ValueError('tooling core authority policy requires at least one governed lane')
    for authority_root in policy.authority_roots:
        if not any(
            _path_is_under(authority_root.path, scan_root) for scan_root in policy.scan_roots
        ):
            raise ValueError(
                f'authority root is outside scan.roots: {authority_root.path.as_posix()}'
            )
    for lane in policy.lanes:
        _validate_lane(policy=policy, lane=lane, family_names=family_names)
    return policy


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_lane(
    *,
    policy: ToolingCoreAuthorityPolicy,
    lane: ToolingCoreAuthorityLane,
    family_names: frozenset,
) -> None:
    if not any(_path_is_under(lane.path, scan_root) for scan_root in policy.scan_roots):
        raise ValueError(f'lane is outside scan.roots: {lane.path.as_posix()}')
    if not any(_lane_matches_authority(lane, root) for root in policy.authority_roots):
        raise ValueError(
            f'lane does not align with any authority root discovery rule: {lane.path.as_posix()}'
        )
    unknown = tuple(family for family in lane.required_core_families if family not in family_names)
    if unknown:
        raise ValueError(
            f'lane references undefined core families {unknown!r}: {lane.path.as_posix()}'
        )


def _path_is_under(path: Path, root: Path) -> bool:
    path_token = path.as_posix()
    root_token = root.as_posix()
    return path_token == root_token or path_token.startswith(root_token + '/')


def _lane_matches_authority(
    lane: ToolingCoreAuthorityLane,
    authority_root: ToolingCoreAuthorityLaneRoot,
) -> bool:
    if authority_root.discovery == _DISCOVERY_ROOT_ONLY:
        return lane.path == authority_root.path
    return lane.path.parent == authority_root.path
