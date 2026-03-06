"""Doc anchors policy helpers.

Responsibility: Load doc anchor checker defaults and patterns from policy TOML.
Usage: Import constants in doc anchor checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_ANCHORS_CODE_FENCE_RE',
    'DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS',
    'DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVES',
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

_DEFAULT_ROOT = ''
_DEFAULT_INCLUDE_ARCHIVES = False
_DEFAULT_INCLUDE_TRANSLATION_BACKUP = False
_DEFAULT_ONLY_READMES = False
_DEFAULT_EXCLUDE_DIRS = ()
_DEFAULT_HEADING_PATTERN = ''
_DEFAULT_LINK_PATTERN = ''
_DEFAULT_CODE_FENCE_PATTERN = ''

# ============================================================================
# Private Helpers
# ============================================================================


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


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback tuple source.
        normalize_paths (bool): Normalize values as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _compile_pattern(raw: object, *, fallback: str, flags: int = 0) -> Pattern[str]:
    """Compile regex pattern with fallback.

    Args:
        raw (object): Candidate regex value.
        fallback (str): Fallback regex value.
        flags (int): Regex flags.

    Returns:
        Pattern[str]: Compiled regex.
    """
    pattern = fallback
    if isinstance(raw, str) and raw.strip():
        pattern = raw.strip()
    try:
        return re.compile(pattern, flags)
    except re.error:
        return re.compile(fallback, flags)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DOC_ANCHORS_DEFAULT_ROOT  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVES  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_ONLY_READMES  # noqa: PLW0603
    global DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS  # noqa: PLW0603
    global DOC_ANCHORS_HEADING_RE  # noqa: PLW0603
    global DOC_ANCHORS_LINK_RE  # noqa: PLW0603
    global DOC_ANCHORS_CODE_FENCE_RE  # noqa: PLW0603

    defaults = payload.get('defaults')
    if isinstance(defaults, dict):
        raw_root = defaults.get('root')
        if isinstance(raw_root, str):
            token = normalize_rel_path(raw_root)
            if token:
                DOC_ANCHORS_DEFAULT_ROOT = token
        DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVES = _as_bool(
            defaults.get('include_archives'),
            fallback=_DEFAULT_INCLUDE_ARCHIVES,
        )
        DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP = _as_bool(
            defaults.get('include_translation_backup'),
            fallback=_DEFAULT_INCLUDE_TRANSLATION_BACKUP,
        )
        DOC_ANCHORS_DEFAULT_ONLY_READMES = _as_bool(
            defaults.get('only_readmes'),
            fallback=_DEFAULT_ONLY_READMES,
        )
        DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS = _as_string_tuple(
            defaults.get('exclude_dirs'),
            fallback=_DEFAULT_EXCLUDE_DIRS,
        )

    patterns = payload.get('patterns')
    if isinstance(patterns, dict):
        DOC_ANCHORS_HEADING_RE = _compile_pattern(
            patterns.get('heading'),
            fallback=_DEFAULT_HEADING_PATTERN,
        )
        DOC_ANCHORS_LINK_RE = _compile_pattern(
            patterns.get('link'),
            fallback=_DEFAULT_LINK_PATTERN,
        )
        DOC_ANCHORS_CODE_FENCE_RE = _compile_pattern(
            patterns.get('code_fence'),
            fallback=_DEFAULT_CODE_FENCE_PATTERN,
            flags=re.DOTALL,
        )


# ============================================================================
# Module State
# ============================================================================

DOC_ANCHORS_DEFAULT_ROOT = _DEFAULT_ROOT
DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVES = _DEFAULT_INCLUDE_ARCHIVES
DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP = _DEFAULT_INCLUDE_TRANSLATION_BACKUP
DOC_ANCHORS_DEFAULT_ONLY_READMES = _DEFAULT_ONLY_READMES
DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS = tuple(_DEFAULT_EXCLUDE_DIRS)
DOC_ANCHORS_HEADING_RE = re.compile(_DEFAULT_HEADING_PATTERN)
DOC_ANCHORS_LINK_RE = re.compile(_DEFAULT_LINK_PATTERN)
DOC_ANCHORS_CODE_FENCE_RE = re.compile(_DEFAULT_CODE_FENCE_PATTERN, re.DOTALL)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_ANCHORS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_ROOT = DOC_ANCHORS_DEFAULT_ROOT
_DEFAULT_INCLUDE_ARCHIVES = DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVES
_DEFAULT_INCLUDE_TRANSLATION_BACKUP = DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP
_DEFAULT_ONLY_READMES = DOC_ANCHORS_DEFAULT_ONLY_READMES
_DEFAULT_EXCLUDE_DIRS = DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS
_DEFAULT_HEADING_PATTERN = DOC_ANCHORS_HEADING_RE
_DEFAULT_LINK_PATTERN = DOC_ANCHORS_LINK_RE
_DEFAULT_CODE_FENCE_PATTERN = DOC_ANCHORS_CODE_FENCE_RE

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_ANCHORS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
