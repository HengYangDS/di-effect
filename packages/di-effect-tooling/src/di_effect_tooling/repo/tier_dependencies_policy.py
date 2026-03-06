"""Tier dependency policy helpers.

Responsibility: Load tier dependency governance rules from policy TOML.
Usage: Import constants in tier dependency checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TIER_DEPENDENCIES_CORE_FORBIDDEN_DEPS',
    'TIER_DEPENDENCIES_FOUNDATION_ALLOWED',
    'TIER_DEPENDENCIES_PLAN_CANDIDATES',
    'TIER_DEPENDENCIES_POLICY_DEFAULT_PATH',
    'TIER_DEPENDENCIES_POLICY_ENV',
    'TIER_DEPENDENCIES_POLICY_PATH',
    'TIER_DEPENDENCIES_TOKEN_MAP',
]

# ============================================================================
# Types and Constants
# ============================================================================

TIER_DEPENDENCIES_POLICY_ENV = 'DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH'
TIER_DEPENDENCIES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/tier_dependencies.toml')
TIER_DEPENDENCIES_POLICY_PATH = TIER_DEPENDENCIES_POLICY_DEFAULT_PATH.as_posix()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _parse_token_map(raw: object) -> Dict[str, str]:
    """Parse token map table from TOML payload."""
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: Dict[str, str] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError('token_map entries must be string key/value pairs')
        token = key.strip()
        package = value.strip()
        if not token or not package:
            raise ValueError('token_map keys and values must be non-empty')
        parsed[token] = package
    return parsed


def _parse_foundation_allowed(raw: object) -> Dict[str, Tuple[str, ...]]:
    """Parse foundation allowlist rows from TOML payload."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    for row in raw:
        if not isinstance(row, dict):
            raise TypeError(f'Expected list[dict], got {type(row).__name__}')
        package = row.get('package')
        deps = row.get('dependencies')
        if not isinstance(package, str):
            raise TypeError('foundation_allowed rows require package:str')
        key = package.strip()
        if not key:
            raise ValueError('foundation_allowed package must be non-empty')
        parsed[key] = _as_string_tuple(deps)
    return parsed


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals."""
    global TIER_DEPENDENCIES_PLAN_CANDIDATES  # noqa: PLW0603
    global TIER_DEPENDENCIES_CORE_FORBIDDEN_DEPS  # noqa: PLW0603
    global TIER_DEPENDENCIES_TOKEN_MAP  # noqa: PLW0603
    global TIER_DEPENDENCIES_FOUNDATION_ALLOWED  # noqa: PLW0603

    plan = payload['plan']
    TIER_DEPENDENCIES_PLAN_CANDIDATES = _as_string_tuple(
        plan['candidates'],
        normalize_paths=True,
    )

    rules = payload['rules']
    TIER_DEPENDENCIES_CORE_FORBIDDEN_DEPS = _as_string_tuple(rules['core_forbidden_dependencies'])

    TIER_DEPENDENCIES_TOKEN_MAP = _parse_token_map(payload['token_map'])
    TIER_DEPENDENCIES_FOUNDATION_ALLOWED = _parse_foundation_allowed(payload['foundation_allowed'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=TIER_DEPENDENCIES_POLICY_ENV,
    default_rel=TIER_DEPENDENCIES_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
