"""Doc uniqueness policy helpers.

Responsibility: Load duplicate/near-duplicate scan defaults from policy TOML.
Usage: Import constants in doc uniqueness checks.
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

DOC_UNIQUENESS_DEFAULT_ROOT = None  # type: object
DOC_UNIQUENESS_DEFAULT_THRESHOLD = None  # type: object
DOC_UNIQUENESS_DEFAULT_MAX_PAIRS = None  # type: object
DOC_UNIQUENESS_MIN_LENGTH_RATIO = None  # type: object
DOC_UNIQUENESS_SKIP_FILENAMES = None  # type: object
DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS = None  # type: object
DOC_UNIQUENESS_CODE_FENCE_RE = None  # type: object
DOC_UNIQUENESS_LINK_RE = None  # type: object
DOC_UNIQUENESS_SPACE_RE = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): Normalize values as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: If the payload is not a list of strings.
    """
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


def _as_float(raw: object) -> float:
    """Convert float-like input into bounded ratio value.

    Args:
        raw (object): Candidate ratio value.

    Returns:
        float: Parsed ratio within [0.0, 1.0].

    Raises:
        TypeError: If the payload is not float-like.
        ValueError: If the ratio cannot be parsed or falls outside [0.0, 1.0].
    """
    if isinstance(raw, (float, int)):
        value = float(raw)
    elif isinstance(raw, str):
        try:
            value = float(raw.strip())
        except ValueError:
            raise ValueError(f'Expected float-like value, got {raw!r}') from None
    else:
        raise TypeError(f'Expected float-like value, got {type(raw).__name__}')
    if value < 0.0 or value > 1.0:
        raise ValueError(f'Expected ratio in [0.0, 1.0], got {value}')
    return value


def _as_positive_int(raw: object) -> int:
    """Convert integer-like input into positive integer.

    Args:
        raw (object): Candidate integer-like value.

    Returns:
        int: Parsed positive integer.

    Raises:
        TypeError: If the value is not int-like.
        ValueError: If the value cannot be parsed or is less than one.
    """
    if isinstance(raw, int):
        value = raw
    if isinstance(raw, str):
        try:
            value = int(raw.strip())
        except ValueError:
            raise ValueError(f'Expected int-like value, got {raw!r}') from None
    elif not isinstance(raw, int):
        raise TypeError(f'Expected int-like value, got {type(raw).__name__}')
    if value < 1:
        raise ValueError(f'Expected positive int, got {value}')
    return value


def _compile_regex(raw: object, *, flags: int = 0) -> Pattern[str]:
    """Compile regex pattern.

    Args:
        raw (object): Candidate regex token.
        flags (int): Regex flags.

    Returns:
        Pattern[str]: Compiled regex pattern.

    Raises:
        TypeError: If the payload is not a string pattern.
        ValueError: If the pattern is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected regex pattern str, got {type(raw).__name__}')
    pattern = raw.strip()
    if not pattern:
        raise ValueError('Regex pattern must be non-empty')
    return re.compile(pattern, flags)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: If the payload contains invalid field types.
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

    defaults = payload['defaults']
    raw_root = defaults['root']
    if not isinstance(raw_root, str):
        raise TypeError(f'Expected defaults.root str, got {type(raw_root).__name__}')
    DOC_UNIQUENESS_DEFAULT_ROOT = normalize_rel_path(raw_root)
    DOC_UNIQUENESS_DEFAULT_THRESHOLD = _as_float(
        defaults['threshold'],
    )
    DOC_UNIQUENESS_DEFAULT_MAX_PAIRS = _as_positive_int(
        defaults['max_pairs'],
    )
    DOC_UNIQUENESS_MIN_LENGTH_RATIO = _as_float(
        defaults['min_length_ratio'],
    )

    filters = payload['filters']
    DOC_UNIQUENESS_SKIP_FILENAMES = _as_string_tuple(
        filters['skip_filenames'],
    )
    DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS = _as_string_tuple(
        filters['skip_path_substrings'],
    )

    patterns = payload['patterns']
    DOC_UNIQUENESS_CODE_FENCE_RE = _compile_regex(
        patterns['code_fence'],
        flags=re.DOTALL,
    )
    DOC_UNIQUENESS_LINK_RE = _compile_regex(
        patterns['link'],
    )
    DOC_UNIQUENESS_SPACE_RE = _compile_regex(
        patterns['space'],
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DOC_UNIQUENESS_POLICY_ENV,
    default_rel=DOC_UNIQUENESS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
