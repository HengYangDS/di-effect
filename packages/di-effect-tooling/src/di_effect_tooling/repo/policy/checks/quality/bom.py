"""BOM check policy helpers.

Responsibility: Load BOM check cache defaults from policy TOML.
Usage: Import constants in package-owned BOM check command surfaces.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

BOM_POLICY_ENV = 'DI_EFFECT_BOM_POLICY_PATH'
BOM_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/bom.toml')
BOM_POLICY_PATH = BOM_POLICY_DEFAULT_PATH.as_posix()
BOM_CACHE_ENABLE_ENV: str
BOM_CACHE_PATH_ENV: str
BOM_DEFAULT_CACHE_PATH: str
BOM_CACHE_VERSION: int
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'BOM_CACHE_ENABLE_ENV',
    'BOM_CACHE_PATH_ENV',
    'BOM_DEFAULT_CACHE_PATH',
    'BOM_CACHE_VERSION',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: Dict[str, object], payload: Dict[str, object]) -> None:
    module_globals = namespace
    cache = mapping_or_empty(payload.get('cache'))
    bind_string_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(
            ('BOM_CACHE_ENABLE_ENV', 'enable_env'),
            ('BOM_CACHE_PATH_ENV', 'path_env'),
        ),
    )
    bind_path_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(('BOM_DEFAULT_CACHE_PATH', 'default_path'),),
    )
    bind_int_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(('BOM_CACHE_VERSION', 'version', 0),),
    )


def _default_policy_values() -> Dict[str, object]:
    values: Dict[str, object] = {}
    _apply_payload(
        values,
        load_toml_policy_strict(
            env_key=BOM_POLICY_ENV,
            default_rel=BOM_POLICY_DEFAULT_PATH,
        ),
    )
    return values


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    values_loader=_default_policy_values,
)
