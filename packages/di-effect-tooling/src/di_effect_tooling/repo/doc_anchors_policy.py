"""Doc anchors policy helpers.

Responsibility: Load doc anchor checker defaults and patterns from policy TOML.
Usage: Import constants in doc anchor checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_ANCHORS_CODE_FENCE_RE',
    'DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS',
    'DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE',
    'DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP',
    'DOC_ANCHORS_DEFAULT_ONLY_READMES',
    'DOC_ANCHORS_DEFAULT_ROOT',
    'DOC_ANCHORS_HEADING_RE',
    'DOC_ANCHORS_LINK_RE',
    'DOC_ANCHORS_POLICY_DEFAULT_PATH',
    'DOC_ANCHORS_POLICY_ENV',
    'DOC_ANCHORS_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_ANCHORS_POLICY_ENV = 'DI_EFFECT_DOC_ANCHORS_POLICY_PATH'
DOC_ANCHORS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_anchors.toml')
DOC_ANCHORS_POLICY_PATH = DOC_ANCHORS_POLICY_DEFAULT_PATH.as_posix()

DOC_ANCHORS_DEFAULT_ROOT = None  # type: object
DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE = None  # type: object
DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP = None  # type: object
DOC_ANCHORS_DEFAULT_ONLY_READMES = None  # type: object
DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS = None  # type: object
DOC_ANCHORS_HEADING_RE = None  # type: object
DOC_ANCHORS_LINK_RE = None  # type: object
DOC_ANCHORS_CODE_FENCE_RE = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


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


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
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


def _compile_pattern(raw: object, *, flags: int = 0) -> Pattern[str]:
    if not isinstance(raw, str):
        raise TypeError(f'Expected regex pattern str, got {type(raw).__name__}')
    pattern = raw.strip()
    if not pattern:
        raise ValueError('Regex pattern must be non-empty')
    return re.compile(pattern, flags)


def _apply_payload(payload: dict) -> None:
    global DOC_ANCHORS_DEFAULT_ROOT  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_ONLY_READMES  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS  # noqa: PLW0603
    global DOC_ANCHORS_HEADING_RE  # noqa: PLW0603
    global DOC_ANCHORS_LINK_RE  # noqa: PLW0603
    global DOC_ANCHORS_CODE_FENCE_RE  # noqa: PLW0603

    defaults = payload['defaults']
    raw_root = defaults['root']
    if not isinstance(raw_root, str):
        raise TypeError(f'Expected defaults.root str, got {type(raw_root).__name__}')
    DOC_ANCHORS_DEFAULT_ROOT = normalize_rel_path(raw_root)
    DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE = _as_bool(defaults['include_archive'])
    DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP = _as_bool(
        defaults['include_translation_backup']
    )
    DOC_ANCHORS_DEFAULT_ONLY_READMES = _as_bool(defaults['only_readmes'])
    DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS = _as_string_tuple(defaults['exclude_dirs'])

    patterns = payload['patterns']
    DOC_ANCHORS_HEADING_RE = _compile_pattern(patterns['heading'])
    DOC_ANCHORS_LINK_RE = _compile_pattern(patterns['link'])
    DOC_ANCHORS_CODE_FENCE_RE = _compile_pattern(
        patterns['code_fence'],
        flags=re.DOTALL,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_ANCHORS_POLICY_ENV,
    default_rel=DOC_ANCHORS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
