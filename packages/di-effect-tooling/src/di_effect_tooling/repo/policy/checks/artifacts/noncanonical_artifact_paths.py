"""Noncanonical artifact path policy helpers.

Responsibility: Load noncanonical artifact markers and cache settings from policy TOML.
Usage: Import constants in noncanonical artifact path checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    NONCANONICAL_ARTIFACT_PATHS_MARKERS: tuple[str, ...]
    NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV: str
    NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV: str
    NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION: int
    NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH: str

# ============================================================================
# Types and Constants
# ============================================================================

NONCANONICAL_ARTIFACT_PATHS_POLICY_ENV = 'DI_EFFECT_NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH'
NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/noncanonical_artifact_paths.toml'
)
NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH = NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'NONCANONICAL_ARTIFACT_PATHS_MARKERS',
    'NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV',
    'NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV',
    'NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION',
    'NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: object) -> None:
    module_globals = namespace
    payload_mapping = mapping_or_empty(payload)
    markers = mapping_or_empty(payload_mapping.get('markers'))
    bind_path_tuple_fields(
        module_globals,
        markers,
        section='markers',
        bindings=(('NONCANONICAL_ARTIFACT_PATHS_MARKERS', 'paths'),),
    )

    cache = mapping_or_empty(payload_mapping.get('cache'))
    raw_env = cache.get('env_enable')
    if not isinstance(raw_env, str):
        raise TypeError(f'Expected env_enable str, got {type(raw_env).__name__}')
    module_globals['NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV'] = raw_env.strip()

    raw_path_env = cache.get('env_path')
    if not isinstance(raw_path_env, str):
        raise TypeError(f'Expected env_path str, got {type(raw_path_env).__name__}')
    module_globals['NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV'] = raw_path_env.strip()

    bind_int_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(('NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION', 'version', 1),),
    )
    bind_path_fields(
        module_globals,
        cache,
        section='cache',
        bindings=(('NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH', 'default_path'),),
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=NONCANONICAL_ARTIFACT_PATHS_POLICY_ENV,
    default_rel=NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
