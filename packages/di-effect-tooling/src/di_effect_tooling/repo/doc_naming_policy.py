"""Doc naming policy helpers.

Responsibility: Load SSOT naming patterns and allowlists from policy TOML.
Usage: Import constants in doc naming checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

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

DOC_NAMING_NAME_PATTERN: object
DOC_NAMING_ADR_PATTERN: object
DOC_NAMING_DOUBLE_PREFIX_PATTERN: object
DOC_NAMING_ROOT_ALLOW_FILES: object
DOC_NAMING_ADR_ALLOW_FILES: object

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


def _as_pattern(raw: object) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected pattern str, got {type(raw).__name__}')
    token = raw.strip()
    if not token:
        raise ValueError('Pattern must be non-empty')
    re.compile(token)
    return token


def _apply_payload(payload: dict) -> None:
    global DOC_NAMING_NAME_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ADR_PATTERN  # noqa: PLW0603
    global DOC_NAMING_DOUBLE_PREFIX_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ROOT_ALLOW_FILES  # noqa: PLW0603
    global DOC_NAMING_ADR_ALLOW_FILES  # noqa: PLW0603

    patterns = payload['patterns']
    DOC_NAMING_NAME_PATTERN = _as_pattern(patterns['name'])
    DOC_NAMING_ADR_PATTERN = _as_pattern(patterns['adr'])
    DOC_NAMING_DOUBLE_PREFIX_PATTERN = _as_pattern(patterns['double_prefix'])

    allow = payload['allow']
    DOC_NAMING_ROOT_ALLOW_FILES = _as_string_tuple(allow['root'])
    DOC_NAMING_ADR_ALLOW_FILES = _as_string_tuple(allow['adr'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_NAMING_POLICY_ENV,
    default_rel=DOC_NAMING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
