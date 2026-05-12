"""Tooling core-authority policy parsing."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.stdlib.datetime import date_fromisoformat
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    _STATUS_MIGRATION_INVENTORY,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    _VALID_DISCOVERY_MODES,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.constants import (
    _VALID_LANE_STATUSES,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLane,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.authority import (
    ToolingCoreAuthorityLaneRoot,
)
from di_effect_tooling.repo.policy.checks.surfaces.governance.authority._tooling_core.policy.model.core import (
    ToolingCoreFamily,
)
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Public API
# ============================================================================


def strict_rel_path_tuple(raw: object, *, label: str) -> Tuple[Path, ...]:
    """Return strict repo-relative paths from one list field."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    return tuple(_strict_rel_path(item, label=label) for item in raw)


def strict_string_tuple(raw: object, *, label: str, lower: bool = False) -> Tuple[str, ...]:
    """Return a non-empty string tuple policy field."""
    values = require_string_tuple(raw, field=label, lower=lower, dedupe=True)
    if not values:
        raise ValueError(f'{label} must contain at least one item')
    return values


def as_guidance_hint(raw: object, *, label: str) -> str:
    """Return the one-line guidance hint rendered from policy segments."""
    return '; '.join(strict_string_tuple(raw, label=label))


def parse_authority_roots(raw: object) -> Tuple[ToolingCoreAuthorityLaneRoot, ...]:
    """Parse governed authority roots."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected authority_roots list, got {type(raw).__name__}')
    roots = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise TypeError(f'Expected authority_roots[{index}] table, got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        path = _strict_rel_path(row.get('path'), label='authority_roots.path')
        normalized = path.as_posix()
        if normalized in seen:
            raise ValueError(f'Duplicate authority root path: {normalized}')
        seen.add(normalized)
        discovery = require_string(
            row.get('discovery'),
            field=f'authority_roots.{normalized}.discovery',
        ).lower()
        if discovery not in _VALID_DISCOVERY_MODES:
            raise ValueError(
                f'authority_roots.{normalized}.discovery must be one of '
                f'{sorted(_VALID_DISCOVERY_MODES)!r}'
            )
        roots.append(ToolingCoreAuthorityLaneRoot(path=path, discovery=discovery))
    return tuple(roots)


def parse_core_families(raw: object) -> Tuple[ToolingCoreFamily, ...]:
    """Parse canonical di-effect-core family rows."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected core_families list, got {type(raw).__name__}')
    families = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise TypeError(f'Expected core_families[{index}] table, got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        name = require_string(row.get('name'), field='core_families.name').lower()
        if name in seen:
            raise ValueError(f'Duplicate core family name: {name}')
        seen.add(name)
        prefixes = strict_string_tuple(
            row.get('module_prefixes'),
            label=f'core_families.{name}.module_prefixes',
        )
        families.append(ToolingCoreFamily(name=name, module_prefixes=prefixes))
    return tuple(families)


def parse_lanes(raw: object) -> Tuple[ToolingCoreAuthorityLane, ...]:
    """Parse governed tooling runtime lanes."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected lanes list, got {type(raw).__name__}')
    lanes = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise TypeError(f'Expected lanes[{index}] table, got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        path = _strict_rel_path(row.get('path'), label='lanes.path')
        normalized = path.as_posix()
        if normalized in seen:
            raise ValueError(f'Duplicate tooling core-authority lane: {normalized}')
        seen.add(normalized)
        status = require_string(row.get('status'), field=f'lanes.{normalized}.status').lower()
        if status not in _VALID_LANE_STATUSES:
            raise ValueError(
                f'lanes.{normalized}.status must be one of {sorted(_VALID_LANE_STATUSES)!r}'
            )
        review_by = _optional_date(row.get('review_by'), label=f'lanes.{normalized}.review_by')
        if status == _STATUS_MIGRATION_INVENTORY and review_by is None:
            raise ValueError(f'migration-inventory tooling lane requires review_by: {normalized}')
        if status != _STATUS_MIGRATION_INVENTORY and review_by is not None:
            raise ValueError(
                f'only migration-inventory tooling lanes may declare review_by: {normalized}'
            )
        lanes.append(
            _build_lane(
                row=row,
                path=path,
                normalized=normalized,
                status=status,
                review_by=review_by,
            )
        )
    return tuple(lanes)


# ============================================================================
# Private Helpers
# ============================================================================


def _strict_rel_path(raw: object, *, label: str) -> Path:
    token = require_string(raw, field=label, normalize_path=True).strip('/')
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return Path(token)


def _optional_date(raw: object, *, label: str) -> Optional[date]:
    if raw is None:
        return None
    token = require_string(raw, field=label)
    try:
        return date_fromisoformat(token)
    except ValueError as exc:
        raise ValueError(f'{label} must use YYYY-MM-DD: {token!r}') from exc


def _build_lane(
    *,
    row: Dict[str, object],
    path: Path,
    normalized: str,
    status: str,
    review_by: Optional[date],
) -> ToolingCoreAuthorityLane:
    return ToolingCoreAuthorityLane(
        path=path,
        owner=require_string(row.get('owner'), field=f'lanes.{normalized}.owner'),
        status=status,
        reason=require_string(row.get('reason'), field=f'lanes.{normalized}.reason'),
        required_core_families=strict_string_tuple(
            row.get('required_core_families'),
            label=f'lanes.{normalized}.required_core_families',
            lower=True,
        ),
        review_by=review_by,
        guidance=require_string(row.get('guidance'), field=f'lanes.{normalized}.guidance'),
    )
