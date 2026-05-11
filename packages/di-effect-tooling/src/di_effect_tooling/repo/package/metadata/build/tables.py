"""Package build-target table resolution helpers.

Responsibility: resolve Hatch build-target tables and normalize raw value shapes.
Usage: import from package build-target validation helpers.
Boundary: pyproject table extraction only; no policy comparison or CLI reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageBuildTargetTables:
    """Resolved Hatch build-target tables for one package."""

    targets: Dict[str, object]
    wheel: Dict[str, object]


def resolve_package_build_target_tables(
    data: Dict[str, object],
    *,
    rel_path: str,
    errors: List[str],
) -> Optional[PackageBuildTargetTables]:
    """Return build target tables or append one structural error."""
    tool = mapping_or_empty(data.get('tool'))
    if not tool:
        errors.append(f'{rel_path}: missing [tool] table')
        return None
    hatch = mapping_or_empty(tool.get('hatch'))
    if not hatch:
        errors.append(f'{rel_path}: missing [tool.hatch] table')
        return None
    build = mapping_or_empty(hatch.get('build'))
    if not build:
        errors.append(f'{rel_path}: missing [tool.hatch.build] table')
        return None
    targets = mapping_or_empty(build.get('targets'))
    if not targets:
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets] table')
        return None
    wheel = mapping_or_empty(targets.get('wheel'))
    if not wheel:
        errors.append(f'{rel_path}: missing [tool.hatch.build.targets.wheel] table')
        return None
    return PackageBuildTargetTables(targets=targets, wheel=wheel)


def as_list(value: object) -> Optional[List[str]]:
    """Return one value as a list of strings when possible."""
    if value is None:
        return None
    if not isinstance(value, list):
        return None
    if not all(isinstance(item, str) for item in value):
        return None
    return [str(item) for item in value]


def as_string_mapping(value: object) -> Optional[Dict[str, str]]:
    """Return one value as a string mapping when possible."""
    if value is None:
        return None
    if not isinstance(value, MappingABC):
        return None
    mapping = mapping_or_empty(value)
    if not all(isinstance(item, str) for item in mapping.values()):
        return None
    return {key: str(item) for key, item in mapping.items()}
