"""JSON rendering policy helpers.

Responsibility: load canonical JSON rendering policy from tracked TOML.
Usage: import constants in gates that validate JSON rendering behavior.
Boundary: parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    JSON_RENDERING_SCAN_ROOTS: tuple[str, ...]
    JSON_RENDERING_SCAN_SUFFIXES: tuple[str, ...]
    JSON_RENDERING_ALLOWED_PATHS: tuple[str, ...]
    JSON_RENDERING_FORBIDDEN_KEYWORD: str
    JSON_RENDERING_FORBIDDEN_BOOL: bool

# ============================================================================
# Types and Constants
# ============================================================================

JSON_RENDERING_POLICY_ENV = 'DI_EFFECT_JSON_RENDERING_POLICY_PATH'
JSON_RENDERING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/json_rendering.toml')
JSON_RENDERING_POLICY_PATH = JSON_RENDERING_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'JSON_RENDERING_SCAN_ROOTS',
    'JSON_RENDERING_SCAN_SUFFIXES',
    'JSON_RENDERING_ALLOWED_PATHS',
    'JSON_RENDERING_FORBIDDEN_KEYWORD',
    'JSON_RENDERING_FORBIDDEN_BOOL',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict[str, object]) -> None:
    scan = mapping_or_empty(payload.get('scan'))
    rule = mapping_or_empty(payload.get('rule'))
    bind_path_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(
            ('JSON_RENDERING_SCAN_ROOTS', 'roots'),
            ('JSON_RENDERING_ALLOWED_PATHS', 'allowed_paths'),
        ),
    )
    bind_string_tuple_fields(
        namespace,
        scan,
        section='scan',
        bindings=(('JSON_RENDERING_SCAN_SUFFIXES', 'suffixes'),),
    )
    bind_string_fields(
        namespace,
        rule,
        section='rule',
        bindings=(('JSON_RENDERING_FORBIDDEN_KEYWORD', 'keyword'),),
    )
    bind_bool_fields(
        namespace,
        rule,
        section='rule',
        bindings=(('JSON_RENDERING_FORBIDDEN_BOOL', 'forbidden_bool'),),
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=JSON_RENDERING_POLICY_ENV,
    default_rel=JSON_RENDERING_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
