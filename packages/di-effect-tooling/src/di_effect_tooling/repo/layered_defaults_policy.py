"""Layered defaults policy helpers.

Responsibility: Load the registry that governs layered script-default profiles.
Usage: Import constants in layered-defaults checks.
Boundary: Parse policy TOML with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES',
    'LAYERED_DEFAULTS_LOADER_FUNCTION',
    'LAYERED_DEFAULTS_LOADER_MODULE',
    'LAYERED_DEFAULTS_LOADER_PACKAGE',
    'LAYERED_DEFAULTS_POLICY_DEFAULT_PATH',
    'LAYERED_DEFAULTS_POLICY_ENV',
    'LAYERED_DEFAULTS_POLICY_PATH',
    'LAYERED_DEFAULTS_PROFILE_ROWS',
]

# ============================================================================
# Types and Constants
# ============================================================================

LAYERED_DEFAULTS_POLICY_ENV = 'DI_EFFECT_LAYERED_DEFAULTS_POLICY_PATH'
LAYERED_DEFAULTS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/layered_defaults.toml')
LAYERED_DEFAULTS_POLICY_PATH = LAYERED_DEFAULTS_POLICY_DEFAULT_PATH.as_posix()

LAYERED_DEFAULTS_LOADER_MODULE: object
LAYERED_DEFAULTS_LOADER_FUNCTION: object
LAYERED_DEFAULTS_LOADER_PACKAGE: object
LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES: object
LAYERED_DEFAULTS_PROFILE_ROWS: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, field: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    value = raw.strip()
    if not value:
        raise ValueError(f'{field} must be non-empty')
    return value


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        value = normalize_rel_path(item) if normalize_paths else item.strip()
        if value:
            values.append(value)
    return tuple(values)


def _parse_profiles(raw: object) -> Tuple[Tuple[str, str, str, Tuple[str, ...]], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    rows = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
        script = normalize_rel_path(_as_string(item_dict['script'], field='profiles.script'))
        env_key = _as_string(item_dict['env_key'], field='profiles.env_key')
        repo_profile = normalize_rel_path(
            _as_string(item_dict['repo_profile'], field='profiles.repo_profile')
        )
        pkgdata_rel = _as_string_tuple(item_dict['pkgdata_rel'])
        if not pkgdata_rel:
            raise ValueError('profiles.pkgdata_rel must be non-empty')
        rows.append((script, env_key, repo_profile, pkgdata_rel))
    return tuple(rows)


def _apply_payload(payload: dict) -> None:
    global LAYERED_DEFAULTS_LOADER_MODULE  # noqa: PLW0603
    global LAYERED_DEFAULTS_LOADER_FUNCTION  # noqa: PLW0603
    global LAYERED_DEFAULTS_LOADER_PACKAGE  # noqa: PLW0603
    global LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES  # noqa: PLW0603
    global LAYERED_DEFAULTS_PROFILE_ROWS  # noqa: PLW0603

    loader = payload['loader']
    LAYERED_DEFAULTS_LOADER_MODULE = _as_string(loader['module'], field='loader.module')
    LAYERED_DEFAULTS_LOADER_FUNCTION = _as_string(loader['function'], field='loader.function')
    LAYERED_DEFAULTS_LOADER_PACKAGE = _as_string(loader['package'], field='loader.package')

    forbidden = payload['forbidden']
    LAYERED_DEFAULTS_FORBIDDEN_CONSTANT_PREFIXES = _as_string_tuple(
        forbidden['script_constant_prefixes']
    )

    LAYERED_DEFAULTS_PROFILE_ROWS = _parse_profiles(payload['profiles'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=LAYERED_DEFAULTS_POLICY_ENV,
    default_rel=LAYERED_DEFAULTS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
