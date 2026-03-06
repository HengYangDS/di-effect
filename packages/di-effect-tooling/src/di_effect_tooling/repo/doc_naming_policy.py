"""Doc naming policy helpers.

Responsibility: Load SSOT naming patterns and allowlists from policy TOML.
Usage: Import constants in doc naming checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_NAMING_POLICY_DEFAULT_PATH',
    'DOC_NAMING_POLICY_ENV',
    'DOC_NAMING_POLICY_PATH',
    'DOC_NAMING_ADR_ALLOW_FILES',
    'DOC_NAMING_ADR_PATTERN',
    'DOC_NAMING_DOUBLE_PREFIX_PATTERN',
    'DOC_NAMING_NAME_PATTERN',
    'DOC_NAMING_ROOT_ALLOW_FILES',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NAMING_POLICY_ENV = 'DI_EFFECT_DOC_NAMING_POLICY_PATH'
DOC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_naming.toml')
DOC_NAMING_POLICY_PATH = DOC_NAMING_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_DOC_NAMING_NAME_PATTERN = ''
_DEFAULT_DOC_NAMING_ADR_PATTERN = ''
_DEFAULT_DOC_NAMING_DOUBLE_PREFIX_PATTERN = ''

_DEFAULT_DOC_NAMING_ROOT_ALLOW_FILES = ()
_DEFAULT_DOC_NAMING_ADR_ALLOW_FILES = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list value.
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


def _as_pattern(raw: object, *, fallback: str) -> str:
    """Return a non-empty regex pattern string.

    Args:
        raw (object): Candidate regex pattern.
        fallback (str): Fallback regex pattern.

    Returns:
        str: Valid regex pattern.
    """
    if not isinstance(raw, str):
        return fallback
    token = raw.strip()
    if not token:
        return fallback
    try:
        re.compile(token)
    except re.error:
        return fallback
    return token


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DOC_NAMING_NAME_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ADR_PATTERN  # noqa: PLW0603
    global DOC_NAMING_DOUBLE_PREFIX_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ROOT_ALLOW_FILES  # noqa: PLW0603
    global DOC_NAMING_ADR_ALLOW_FILES  # noqa: PLW0603

    patterns = payload.get('patterns')
    if isinstance(patterns, dict):
        DOC_NAMING_NAME_PATTERN = _as_pattern(
            patterns.get('name'),
            fallback=_DEFAULT_DOC_NAMING_NAME_PATTERN,
        )
        DOC_NAMING_ADR_PATTERN = _as_pattern(
            patterns.get('adr'),
            fallback=_DEFAULT_DOC_NAMING_ADR_PATTERN,
        )
        DOC_NAMING_DOUBLE_PREFIX_PATTERN = _as_pattern(
            patterns.get('double_prefix'),
            fallback=_DEFAULT_DOC_NAMING_DOUBLE_PREFIX_PATTERN,
        )

    allow = payload.get('allow')
    if isinstance(allow, dict):
        DOC_NAMING_ROOT_ALLOW_FILES = _as_string_tuple(
            allow.get('root'),
            fallback=_DEFAULT_DOC_NAMING_ROOT_ALLOW_FILES,
        )
        DOC_NAMING_ADR_ALLOW_FILES = _as_string_tuple(
            allow.get('adr'),
            fallback=_DEFAULT_DOC_NAMING_ADR_ALLOW_FILES,
        )


# ============================================================================
# Module State
# ============================================================================

DOC_NAMING_NAME_PATTERN = _DEFAULT_DOC_NAMING_NAME_PATTERN
DOC_NAMING_ADR_PATTERN = _DEFAULT_DOC_NAMING_ADR_PATTERN
DOC_NAMING_DOUBLE_PREFIX_PATTERN = _DEFAULT_DOC_NAMING_DOUBLE_PREFIX_PATTERN
DOC_NAMING_ROOT_ALLOW_FILES = tuple(_DEFAULT_DOC_NAMING_ROOT_ALLOW_FILES)
DOC_NAMING_ADR_ALLOW_FILES = tuple(_DEFAULT_DOC_NAMING_ADR_ALLOW_FILES)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_NAMING_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_DOC_NAMING_NAME_PATTERN = DOC_NAMING_NAME_PATTERN
_DEFAULT_DOC_NAMING_ADR_PATTERN = DOC_NAMING_ADR_PATTERN
_DEFAULT_DOC_NAMING_DOUBLE_PREFIX_PATTERN = DOC_NAMING_DOUBLE_PREFIX_PATTERN
_DEFAULT_DOC_NAMING_ROOT_ALLOW_FILES = DOC_NAMING_ROOT_ALLOW_FILES
_DEFAULT_DOC_NAMING_ADR_ALLOW_FILES = DOC_NAMING_ADR_ALLOW_FILES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_NAMING_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
