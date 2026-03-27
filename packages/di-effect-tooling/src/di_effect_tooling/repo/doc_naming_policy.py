"""Doc naming policy helpers.

Responsibility: Load naming patterns and allowlists from policy TOML.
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
    'DOC_NAMING_GOVERNED_ROOT',
    'DOC_NAMING_GENERAL_PATTERN',
    'DOC_NAMING_ORDERED_PATTERN',
    'DOC_NAMING_ADR_PATTERN',
    'DOC_NAMING_FORBIDDEN_PATTERN',
    'DOC_NAMING_DOCS_CONVENTION_FILES',
    'DOC_NAMING_REPO_CONVENTION_FILES',
    'DOC_NAMING_EXEMPT_FILES',
    'DOC_NAMING_ORDERED_DIRS',
    'DOC_NAMING_EXEMPT_DIRS',
    'DOC_NAMING_ROOT_ALLOW_FILES',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_NAMING_POLICY_ENV = 'DI_EFFECT_DOC_NAMING_POLICY_PATH'
DOC_NAMING_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_naming.toml')
DOC_NAMING_POLICY_PATH = DOC_NAMING_POLICY_DEFAULT_PATH.as_posix()

DOC_NAMING_GOVERNED_ROOT: str
DOC_NAMING_GENERAL_PATTERN: str
DOC_NAMING_ORDERED_PATTERN: str
DOC_NAMING_ADR_PATTERN: str
DOC_NAMING_FORBIDDEN_PATTERN: str
DOC_NAMING_DOCS_CONVENTION_FILES: Tuple[str, ...]
DOC_NAMING_REPO_CONVENTION_FILES: Tuple[str, ...]
DOC_NAMING_EXEMPT_FILES: Tuple[str, ...]
DOC_NAMING_ORDERED_DIRS: Tuple[str, ...]
DOC_NAMING_EXEMPT_DIRS: Tuple[str, ...]

# Keep legacy aliases for backward compat
DOC_NAMING_NAME_PATTERN: str
DOC_NAMING_DOUBLE_PREFIX_PATTERN: str
DOC_NAMING_ROOT_ALLOW_FILES: Tuple[str, ...]
DOC_NAMING_ADR_ALLOW_FILES: Tuple[str, ...]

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


def _as_rel_path(raw: object, *, label: str) -> str:
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = raw.strip().replace('\\', '/').strip('/')
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _apply_payload(payload: dict) -> None:
    global DOC_NAMING_GOVERNED_ROOT  # noqa: PLW0603
    global DOC_NAMING_GENERAL_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ORDERED_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ADR_PATTERN  # noqa: PLW0603
    global DOC_NAMING_FORBIDDEN_PATTERN  # noqa: PLW0603
    global DOC_NAMING_DOCS_CONVENTION_FILES  # noqa: PLW0603
    global DOC_NAMING_REPO_CONVENTION_FILES  # noqa: PLW0603
    global DOC_NAMING_EXEMPT_FILES  # noqa: PLW0603
    global DOC_NAMING_ORDERED_DIRS  # noqa: PLW0603
    global DOC_NAMING_EXEMPT_DIRS  # noqa: PLW0603
    global DOC_NAMING_NAME_PATTERN  # noqa: PLW0603
    global DOC_NAMING_DOUBLE_PREFIX_PATTERN  # noqa: PLW0603
    global DOC_NAMING_ROOT_ALLOW_FILES  # noqa: PLW0603
    global DOC_NAMING_ADR_ALLOW_FILES  # noqa: PLW0603

    scope = payload.get('scope', {})
    DOC_NAMING_GOVERNED_ROOT = _as_rel_path(
        scope.get('governed_root', 'docs'), label='scope.governed_root'
    )

    patterns = payload['patterns']
    DOC_NAMING_GENERAL_PATTERN = _as_pattern(patterns['general'])
    DOC_NAMING_ORDERED_PATTERN = _as_pattern(patterns['ordered'])
    DOC_NAMING_ADR_PATTERN = _as_pattern(patterns['adr'])
    DOC_NAMING_FORBIDDEN_PATTERN = _as_pattern(patterns['forbidden'])

    allow = payload['allow']
    DOC_NAMING_EXEMPT_FILES = _as_string_tuple(allow['exempt'])
    DOC_NAMING_DOCS_CONVENTION_FILES = DOC_NAMING_EXEMPT_FILES
    DOC_NAMING_REPO_CONVENTION_FILES = _as_string_tuple(
        allow.get('repo_convention_files', list(DOC_NAMING_EXEMPT_FILES))
    )
    DOC_NAMING_ROOT_ALLOW_FILES = _as_string_tuple(allow.get('root_allow_files', []))
    DOC_NAMING_ORDERED_DIRS = _as_string_tuple(allow['ordered_dirs'])
    DOC_NAMING_EXEMPT_DIRS = _as_string_tuple(allow.get('exempt_dirs', []))

    # Legacy aliases
    DOC_NAMING_NAME_PATTERN = DOC_NAMING_GENERAL_PATTERN
    DOC_NAMING_DOUBLE_PREFIX_PATTERN = DOC_NAMING_FORBIDDEN_PATTERN
    DOC_NAMING_ADR_ALLOW_FILES = DOC_NAMING_EXEMPT_FILES


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_NAMING_POLICY_ENV,
    default_rel=DOC_NAMING_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
