"""Optional dependencies policy helpers.

Responsibility: Load optional dependency governance rules from policy TOML.
Usage: Import constants in optional dependency checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    OPTIONAL_DEPENDENCIES_SOURCE_HINTS: tuple[str, ...]
    OPTIONAL_DEPENDENCIES_IGNORE_UNUSED: dict[str, tuple[str, ...]]

# ============================================================================
# Types and Constants
# ============================================================================

OPTIONAL_DEPENDENCIES_POLICY_ENV = 'DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH'
OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/optional_dependencies.toml')
OPTIONAL_DEPENDENCIES_POLICY_PATH = OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'OPTIONAL_DEPENDENCIES_SOURCE_HINTS',
    'OPTIONAL_DEPENDENCIES_IGNORE_UNUSED',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_ignore_unused(raw: object) -> dict[str, tuple[str, ...]]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: dict[str, tuple[str, ...]] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        row = cast(dict[str, object], item)
        raw_package = row.get('package')
        raw_deps = row.get('deps')
        if not isinstance(raw_package, str) or not isinstance(raw_deps, list):
            raise TypeError('ignore_unused row must contain package:str and deps:list[str]')
        package_name = require_string(raw_package, field='ignore_unused.package')
        parsed[package_name] = require_string_tuple(raw_deps, field='ignore_unused.deps')
    return parsed


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    scan = payload['scan']
    module_globals['OPTIONAL_DEPENDENCIES_SOURCE_HINTS'] = require_string_tuple(
        scan['source_hints'],
        field='scan.source_hints',
    )

    module_globals['OPTIONAL_DEPENDENCIES_IGNORE_UNUSED'] = _parse_ignore_unused(
        payload['ignore_unused']
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=OPTIONAL_DEPENDENCIES_POLICY_ENV,
    default_rel=OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
