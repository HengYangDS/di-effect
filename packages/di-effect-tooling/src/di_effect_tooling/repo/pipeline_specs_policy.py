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
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PIPELINE_SPECS_BUILDERS',
    'PIPELINE_SPECS_IGNORED_ISSUE_KEYS',
    'PIPELINE_SPECS_POLICY_DEFAULT_PATH',
    'PIPELINE_SPECS_POLICY_ENV',
    'PIPELINE_SPECS_POLICY_PATH',
    'PIPELINE_SPECS_VALIDATION_PROFILE',
    'PIPELINE_SPECS_VALIDATION_STRICT',
]

# ============================================================================
# Types and Constants
# ============================================================================

PIPELINE_SPECS_POLICY_ENV = 'DI_EFFECT_PIPELINE_SPECS_POLICY_PATH'
PIPELINE_SPECS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/pipeline_specs.toml')
PIPELINE_SPECS_POLICY_PATH = PIPELINE_SPECS_POLICY_DEFAULT_PATH.as_posix()

_ALLOWED_BUILDER_MODES = ('base_dir', 'base_dir_db_csv', 'no_args')

PIPELINE_SPECS_VALIDATION_STRICT = None  # type: object
PIPELINE_SPECS_VALIDATION_PROFILE = None  # type: object
PIPELINE_SPECS_IGNORED_ISSUE_KEYS = None  # type: object
PIPELINE_SPECS_BUILDERS = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_bool(raw: object) -> bool:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    raise TypeError(f'Expected bool-like value, got {raw!r}')


def _parse_builders(raw: object) -> Tuple[Tuple[str, str, str, str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_mapping = cast(Dict[str, object], item)
        label = item_mapping['label']
        module = item_mapping['module']
        callable_name = item_mapping['callable']
        mode = item_mapping['mode']
        if (
            not isinstance(label, str)
            or not isinstance(module, str)
            or not isinstance(callable_name, str)
            or not isinstance(mode, str)
        ):
            raise TypeError('spec_builders rows require str fields: label, module, callable, mode')
        label_token = label.strip()
        module_token = module.strip()
        callable_token = callable_name.strip()
        mode_token = mode.strip()
        if not label_token or not module_token or not callable_token:
            raise ValueError('spec_builders label/module/callable must be non-empty')
        if mode_token not in _ALLOWED_BUILDER_MODES:
            raise ValueError(
                f'spec_builders.mode must be one of {_ALLOWED_BUILDER_MODES}, got {mode_token!r}'
            )
        rows.append((label_token, module_token, callable_token, mode_token))
    return tuple(rows)


def _apply_payload(payload: dict) -> None:
    global PIPELINE_SPECS_VALIDATION_STRICT  # noqa: PLW0603
    global PIPELINE_SPECS_VALIDATION_PROFILE  # noqa: PLW0603
    global PIPELINE_SPECS_IGNORED_ISSUE_KEYS  # noqa: PLW0603
    global PIPELINE_SPECS_BUILDERS  # noqa: PLW0603

    validation = payload['validation']
    PIPELINE_SPECS_VALIDATION_STRICT = _as_bool(validation['strict'])
    raw_profile = validation['profile']
    if not isinstance(raw_profile, str):
        raise TypeError(f'Expected validation.profile str, got {type(raw_profile).__name__}')
    PIPELINE_SPECS_VALIDATION_PROFILE = raw_profile.strip()
    PIPELINE_SPECS_IGNORED_ISSUE_KEYS = _as_string_tuple(validation['ignored_issue_keys'])
    PIPELINE_SPECS_BUILDERS = _parse_builders(payload['spec_builders'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PIPELINE_SPECS_POLICY_ENV,
    default_rel=PIPELINE_SPECS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
