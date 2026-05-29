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
    OPTIONAL_DEPENDENCIES_PYDANTIC_MODE: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR: str
    OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

OPTIONAL_DEPENDENCIES_POLICY_ENV = 'DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH'
OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/optional_dependencies.toml')
OPTIONAL_DEPENDENCIES_POLICY_PATH = OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'OPTIONAL_DEPENDENCIES_SOURCE_HINTS',
    'OPTIONAL_DEPENDENCIES_IGNORE_UNUSED',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_MODE',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR',
    'OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES',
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
    pydantic = payload['pydantic']
    if not isinstance(pydantic, dict):
        raise TypeError(f'Expected pydantic dict, got {type(pydantic).__name__}')
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_MODE'] = require_string(
        pydantic.get('mode'),
        field='pydantic.mode',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE'] = require_string(
        pydantic.get('owner_package'),
        field='pydantic.owner_package',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA'] = require_string(
        pydantic.get('extra'),
        field='pydantic.extra',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY'] = require_string(
        pydantic.get('runtime_family'),
        field='pydantic.runtime_family',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR'] = require_string(
        pydantic.get('required_validator'),
        field='pydantic.required_validator',
    )
    module_globals['OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES'] = require_string_tuple(
        pydantic.get('promotion_requires'),
        field='pydantic.promotion_requires',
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
