"""JSON rendering policy helpers.

Responsibility: Load canonical JSON rendering policy from tracked TOML.
Usage: Import constants in gates that validate JSON rendering behavior.
Boundary: Parse policy file with strict validation only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'JSON_RENDERING_ALLOWED_PATHS',
    'JSON_RENDERING_FORBIDDEN_BOOL',
    'JSON_RENDERING_FORBIDDEN_KEYWORD',
    'JSON_RENDERING_POLICY_DEFAULT_PATH',
    'JSON_RENDERING_POLICY_ENV',
    'JSON_RENDERING_POLICY_PATH',
    'JSON_RENDERING_SCAN_ROOTS',
    'JSON_RENDERING_SCAN_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

JSON_RENDERING_POLICY_ENV = 'DI_EFFECT_JSON_RENDERING_POLICY_PATH'
JSON_RENDERING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/json_rendering.toml')
JSON_RENDERING_POLICY_PATH = JSON_RENDERING_POLICY_DEFAULT_PATH.as_posix()


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Convert one raw list payload into a normalized string tuple."""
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


def _as_keyword(raw: object) -> str:
    """Validate one keyword token."""
    if not isinstance(raw, str):
        raise TypeError(f'Expected str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError('rule.keyword must be non-empty')
    return token


def _as_bool(raw: object) -> bool:
    """Validate one boolean token."""
    if not isinstance(raw, bool):
        raise TypeError(f'Expected bool, got {type(raw).__name__}')
    return raw


def _apply_payload(payload: dict) -> None:
    """Apply one loaded policy payload to module globals."""
    global JSON_RENDERING_SCAN_ROOTS  # noqa: PLW0603
    global JSON_RENDERING_SCAN_SUFFIXES  # noqa: PLW0603
    global JSON_RENDERING_ALLOWED_PATHS  # noqa: PLW0603
    global JSON_RENDERING_FORBIDDEN_KEYWORD  # noqa: PLW0603
    global JSON_RENDERING_FORBIDDEN_BOOL  # noqa: PLW0603

    scan = payload['scan']
    rule = payload['rule']

    JSON_RENDERING_SCAN_ROOTS = _as_string_tuple(scan['roots'], normalize_paths=True)
    JSON_RENDERING_SCAN_SUFFIXES = _as_string_tuple(scan['suffixes'])
    JSON_RENDERING_ALLOWED_PATHS = _as_string_tuple(scan['allowed_paths'], normalize_paths=True)
    JSON_RENDERING_FORBIDDEN_KEYWORD = _as_keyword(rule['keyword'])
    JSON_RENDERING_FORBIDDEN_BOOL = _as_bool(rule['forbidden_bool'])


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=JSON_RENDERING_POLICY_ENV,
    default_rel=JSON_RENDERING_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
