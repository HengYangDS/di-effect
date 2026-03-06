"""Doc uniqueness policy helpers.

Responsibility: Load duplicate/near-duplicate scan defaults from policy TOML.
Usage: Import constants in doc uniqueness checks.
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
    'DOC_UNIQUENESS_CODE_FENCE_RE',
    'DOC_UNIQUENESS_DEFAULT_MAX_PAIRS',
    'DOC_UNIQUENESS_DEFAULT_ROOT',
    'DOC_UNIQUENESS_DEFAULT_THRESHOLD',
    'DOC_UNIQUENESS_LINK_RE',
    'DOC_UNIQUENESS_MIN_LENGTH_RATIO',
    'DOC_UNIQUENESS_POLICY_DEFAULT_PATH',
    'DOC_UNIQUENESS_POLICY_ENV',
    'DOC_UNIQUENESS_POLICY_PATH',
    'DOC_UNIQUENESS_SKIP_FILENAMES',
    'DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS',
    'DOC_UNIQUENESS_SPACE_RE',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_UNIQUENESS_POLICY_ENV = 'DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH'
DOC_UNIQUENESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/doc_uniqueness.toml')
DOC_UNIQUENESS_POLICY_PATH = DOC_UNIQUENESS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_ROOT = ''
_DEFAULT_THRESHOLD = 1.0
_DEFAULT_MAX_PAIRS = 1
_DEFAULT_MIN_LENGTH_RATIO = 1.0
_DEFAULT_SKIP_FILENAMES = ()
_DEFAULT_SKIP_PATH_SUBSTRINGS = ()
_DEFAULT_CODE_FENCE_PATTERN = ''
_DEFAULT_LINK_PATTERN = ''
_DEFAULT_SPACE_PATTERN = ''

# ============================================================================
# Private Helpers
# ============================================================================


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


def _as_float(raw: object, *, fallback: float) -> float:
    """Convert float-like input into bounded ratio value.

    Args:
        raw (object): Candidate ratio value.
        fallback (float): Fallback ratio value.

    Returns:
        float: Parsed ratio within [0.0, 1.0], or fallback.
    """
    if isinstance(raw, (float, int)):
        value = float(raw)
    elif isinstance(raw, str):
        try:
            value = float(raw.strip())
        except ValueError:
            return fallback
    else:
        return fallback
    if value < 0.0 or value > 1.0:
        return fallback
    return value


def _as_positive_int(raw: object, *, fallback: int) -> int:
    """Convert integer-like input into positive integer.

    Args:
        raw (object): Candidate integer-like value.
        fallback (int): Fallback integer value.

    Returns:
        int: Parsed positive integer, or fallback.
    """
    if isinstance(raw, int):
        return raw if raw >= 1 else fallback
    if isinstance(raw, str):
        try:
            parsed = int(raw.strip())
        except ValueError:
            return fallback
        return parsed if parsed >= 1 else fallback
    return fallback


def _compile_regex(raw: object, *, fallback: str, flags: int = 0) -> Pattern[str]:
    """Compile regex pattern with fallback.

    Args:
        raw (object): Candidate regex token.
        fallback (str): Fallback regex token.
        flags (int): Regex flags.

    Returns:
        Pattern[str]: Compiled regex pattern.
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
    global DOC_UNIQUENESS_DEFAULT_ROOT  # noqa: PLW0603
    global DOC_UNIQUENESS_DEFAULT_THRESHOLD  # noqa: PLW0603
    global DOC_UNIQUENESS_DEFAULT_MAX_PAIRS  # noqa: PLW0603
    global DOC_UNIQUENESS_MIN_LENGTH_RATIO  # noqa: PLW0603
    global DOC_UNIQUENESS_SKIP_FILENAMES  # noqa: PLW0603
    global DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS  # noqa: PLW0603
    global DOC_UNIQUENESS_CODE_FENCE_RE  # noqa: PLW0603
    global DOC_UNIQUENESS_LINK_RE  # noqa: PLW0603
    global DOC_UNIQUENESS_SPACE_RE  # noqa: PLW0603

    defaults = payload.get('defaults')
    if isinstance(defaults, dict):
        raw_root = defaults.get('root')
        if isinstance(raw_root, str):
            token = normalize_rel_path(raw_root)
            if token:
                DOC_UNIQUENESS_DEFAULT_ROOT = token
        DOC_UNIQUENESS_DEFAULT_THRESHOLD = _as_float(
            defaults.get('threshold'),
            fallback=_DEFAULT_THRESHOLD,
        )
        DOC_UNIQUENESS_DEFAULT_MAX_PAIRS = _as_positive_int(
            defaults.get('max_pairs'),
            fallback=_DEFAULT_MAX_PAIRS,
        )
        DOC_UNIQUENESS_MIN_LENGTH_RATIO = _as_float(
            defaults.get('min_length_ratio'),
            fallback=_DEFAULT_MIN_LENGTH_RATIO,
        )

    filters = payload.get('filters')
    if isinstance(filters, dict):
        DOC_UNIQUENESS_SKIP_FILENAMES = _as_string_tuple(
            filters.get('skip_filenames'),
            fallback=_DEFAULT_SKIP_FILENAMES,
        )
        DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS = _as_string_tuple(
            filters.get('skip_path_substrings'),
            fallback=_DEFAULT_SKIP_PATH_SUBSTRINGS,
        )

    patterns = payload.get('patterns')
    if isinstance(patterns, dict):
        DOC_UNIQUENESS_CODE_FENCE_RE = _compile_regex(
            patterns.get('code_fence'),
            fallback=_DEFAULT_CODE_FENCE_PATTERN,
            flags=re.DOTALL,
        )
        DOC_UNIQUENESS_LINK_RE = _compile_regex(
            patterns.get('link'),
            fallback=_DEFAULT_LINK_PATTERN,
        )
        DOC_UNIQUENESS_SPACE_RE = _compile_regex(
            patterns.get('space'),
            fallback=_DEFAULT_SPACE_PATTERN,
        )


# ============================================================================
# Module State
# ============================================================================

DOC_UNIQUENESS_DEFAULT_ROOT = _DEFAULT_ROOT
DOC_UNIQUENESS_DEFAULT_THRESHOLD = _DEFAULT_THRESHOLD
DOC_UNIQUENESS_DEFAULT_MAX_PAIRS = _DEFAULT_MAX_PAIRS
DOC_UNIQUENESS_MIN_LENGTH_RATIO = _DEFAULT_MIN_LENGTH_RATIO
DOC_UNIQUENESS_SKIP_FILENAMES = tuple(_DEFAULT_SKIP_FILENAMES)
DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS = tuple(_DEFAULT_SKIP_PATH_SUBSTRINGS)
DOC_UNIQUENESS_CODE_FENCE_RE = re.compile(_DEFAULT_CODE_FENCE_PATTERN, re.DOTALL)
DOC_UNIQUENESS_LINK_RE = re.compile(_DEFAULT_LINK_PATTERN)
DOC_UNIQUENESS_SPACE_RE = re.compile(_DEFAULT_SPACE_PATTERN)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DOC_UNIQUENESS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_ROOT = DOC_UNIQUENESS_DEFAULT_ROOT
_DEFAULT_THRESHOLD = DOC_UNIQUENESS_DEFAULT_THRESHOLD
_DEFAULT_MAX_PAIRS = DOC_UNIQUENESS_DEFAULT_MAX_PAIRS
_DEFAULT_MIN_LENGTH_RATIO = DOC_UNIQUENESS_MIN_LENGTH_RATIO
_DEFAULT_SKIP_FILENAMES = DOC_UNIQUENESS_SKIP_FILENAMES
_DEFAULT_SKIP_PATH_SUBSTRINGS = DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS
_DEFAULT_CODE_FENCE_PATTERN = DOC_UNIQUENESS_CODE_FENCE_RE
_DEFAULT_LINK_PATTERN = DOC_UNIQUENESS_LINK_RE
_DEFAULT_SPACE_PATTERN = DOC_UNIQUENESS_SPACE_RE

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DOC_UNIQUENESS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
