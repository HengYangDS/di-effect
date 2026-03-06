"""Pipeline specs policy helpers.

Responsibility: Load pipeline spec validation defaults from policy TOML.
Usage: Import constants in pipeline spec checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override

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

_DEFAULT_VALIDATION_STRICT = False
_DEFAULT_VALIDATION_PROFILE = ''
_DEFAULT_IGNORED_ISSUE_KEYS = ()
_ALLOWED_BUILDER_MODES = ('base_dir', 'base_dir_db_csv', 'no_args')
_DEFAULT_BUILDERS = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _as_bool(raw: object, *, fallback: bool) -> bool:
    """Convert boolean-like input to bool.

    Args:
        raw (object): Candidate boolean value.
        fallback (bool): Fallback boolean value.

    Returns:
        bool: Parsed boolean value.
    """
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        token = raw.strip().lower()
        if token in {'1', 'true', 'yes', 'y', 'on'}:
            return True
        if token in {'0', 'false', 'no', 'n', 'off'}:
            return False
    return fallback


def _parse_builders(raw: object) -> Tuple[Tuple[str, str, str, str], ...]:
    """Parse spec builder rows.

    Args:
        raw (object): Raw ``[[spec_builders]]`` payload.

    Returns:
        Tuple[Tuple[str, str, str, str], ...]: Parsed builder rows.
    """
    if not isinstance(raw, list):
        return tuple(_DEFAULT_BUILDERS)
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        label = item.get('label')
        module = item.get('module')
        callable_name = item.get('callable')
        mode = item.get('mode')
        if (
            not isinstance(label, str)
            or not isinstance(module, str)
            or not isinstance(callable_name, str)
            or not isinstance(mode, str)
        ):
            continue
        label_token = label.strip()
        module_token = module.strip()
        callable_token = callable_name.strip()
        mode_token = mode.strip()
        if not label_token or not module_token or not callable_token:
            continue
        if mode_token not in _ALLOWED_BUILDER_MODES:
            continue
        rows.append((label_token, module_token, callable_token, mode_token))
    return tuple(rows) if rows else tuple(_DEFAULT_BUILDERS)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PIPELINE_SPECS_VALIDATION_STRICT  # noqa: PLW0603
    global PIPELINE_SPECS_VALIDATION_PROFILE  # noqa: PLW0603
    global PIPELINE_SPECS_IGNORED_ISSUE_KEYS  # noqa: PLW0603
    global PIPELINE_SPECS_BUILDERS  # noqa: PLW0603

    validation = payload.get('validation')
    if isinstance(validation, dict):
        PIPELINE_SPECS_VALIDATION_STRICT = _as_bool(
            validation.get('strict'),
            fallback=_DEFAULT_VALIDATION_STRICT,
        )
        raw_profile = validation.get('profile')
        if isinstance(raw_profile, str) and raw_profile.strip():
            PIPELINE_SPECS_VALIDATION_PROFILE = raw_profile.strip()
        PIPELINE_SPECS_IGNORED_ISSUE_KEYS = _as_string_tuple(
            validation.get('ignored_issue_keys'),
            fallback=_DEFAULT_IGNORED_ISSUE_KEYS,
        )

    PIPELINE_SPECS_BUILDERS = _parse_builders(payload.get('spec_builders'))


# ============================================================================
# Module State
# ============================================================================

PIPELINE_SPECS_VALIDATION_STRICT = _DEFAULT_VALIDATION_STRICT
PIPELINE_SPECS_VALIDATION_PROFILE = _DEFAULT_VALIDATION_PROFILE
PIPELINE_SPECS_IGNORED_ISSUE_KEYS = tuple(_DEFAULT_IGNORED_ISSUE_KEYS)
PIPELINE_SPECS_BUILDERS = tuple(_DEFAULT_BUILDERS)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=PIPELINE_SPECS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_VALIDATION_STRICT = PIPELINE_SPECS_VALIDATION_STRICT
_DEFAULT_VALIDATION_PROFILE = PIPELINE_SPECS_VALIDATION_PROFILE
_DEFAULT_IGNORED_ISSUE_KEYS = PIPELINE_SPECS_IGNORED_ISSUE_KEYS
_DEFAULT_BUILDERS = PIPELINE_SPECS_BUILDERS

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=PIPELINE_SPECS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
