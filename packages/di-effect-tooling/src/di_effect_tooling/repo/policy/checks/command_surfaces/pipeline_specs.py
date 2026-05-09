"""Pipeline specs policy helpers.

Responsibility: Load pipeline spec validation defaults from policy TOML.
Usage: Import constants in pipeline spec checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_string_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool_like
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_SPECS_POLICY_ENV = 'DI_EFFECT_PIPELINE_SPECS_POLICY_PATH'
PIPELINE_SPECS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/pipeline_specs.toml')
PIPELINE_SPECS_POLICY_PATH = PIPELINE_SPECS_POLICY_DEFAULT_PATH.as_posix()
_ALLOWED_BUILDER_MODES = ('base_dir', 'base_dir_db_csv', 'no_args')
PIPELINE_SPECS_VALIDATION_STRICT: bool
PIPELINE_SPECS_VALIDATION_PROFILE: str
PIPELINE_SPECS_IGNORED_ISSUE_KEYS: Tuple[str, ...]
PIPELINE_SPECS_BUILDERS: Tuple[Tuple[str, str, str, str], ...]

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_builders(raw: object) -> Tuple[Tuple[str, str, str, str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_mapping = mapping_or_empty(item)
        label_token = require_string(item_mapping.get('label'), field='spec_builders.label')
        module_token = require_string(item_mapping.get('module'), field='spec_builders.module')
        callable_token = require_string(
            item_mapping.get('callable'),
            field='spec_builders.callable',
        )
        mode_token = require_string(item_mapping.get('mode'), field='spec_builders.mode')
        if mode_token not in _ALLOWED_BUILDER_MODES:
            raise ValueError(
                f'spec_builders.mode must be one of {_ALLOWED_BUILDER_MODES}, got {mode_token!r}'
            )
        rows.append((label_token, module_token, callable_token, mode_token))
    return tuple(rows)


def _apply_payload(namespace: Dict[str, object], payload: object) -> None:
    module_globals = namespace
    payload_mapping = mapping_or_empty(payload)
    validation = mapping_or_empty(payload_mapping.get('validation'))
    module_globals['PIPELINE_SPECS_VALIDATION_STRICT'] = require_bool_like(validation.get('strict'))
    bind_string_fields(
        module_globals,
        validation,
        section='validation',
        bindings=(('PIPELINE_SPECS_VALIDATION_PROFILE', 'profile'),),
    )
    bind_string_tuple_fields(
        module_globals,
        validation,
        section='validation',
        bindings=(('PIPELINE_SPECS_IGNORED_ISSUE_KEYS', 'ignored_issue_keys'),),
    )
    module_globals['PIPELINE_SPECS_BUILDERS'] = _parse_builders(
        payload_mapping.get('spec_builders')
    )


# ============================================================================
# Module State
# ============================================================================

_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'PIPELINE_SPECS_VALIDATION_STRICT',
    'PIPELINE_SPECS_VALIDATION_PROFILE',
    'PIPELINE_SPECS_IGNORED_ISSUE_KEYS',
    'PIPELINE_SPECS_BUILDERS',
)
_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=PIPELINE_SPECS_POLICY_ENV,
    default_rel=PIPELINE_SPECS_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
