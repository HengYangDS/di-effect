"""Noncanonical artifact path policy helpers.

Responsibility: Load noncanonical artifact markers and cache settings from policy TOML.
Usage: Import constants in noncanonical artifact path checks.
Boundary: Parse policy file with strict validation.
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
    'NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV',
    'NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV',
    'NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION',
    'NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH',
    'NONCANONICAL_ARTIFACT_PATHS_MARKERS',
    'NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH',
    'NONCANONICAL_ARTIFACT_PATHS_POLICY_ENV',
    'NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

NONCANONICAL_ARTIFACT_PATHS_POLICY_ENV = 'DI_EFFECT_NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH'
NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/noncanonical_artifact_paths.toml'
)
NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH = NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH.as_posix()

NONCANONICAL_ARTIFACT_PATHS_MARKERS = None  # type: object
NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV = None  # type: object
NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV = None  # type: object
NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION = None  # type: object
NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH = None  # type: object


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.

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
        token = normalize_rel_path(item)
        if token:
            values.append(token)
    return tuple(values)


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


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: If the payload contains invalid field types.
    """
    global NONCANONICAL_ARTIFACT_PATHS_MARKERS  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH  # noqa: PLW0603

    markers = payload['markers']
    NONCANONICAL_ARTIFACT_PATHS_MARKERS = _as_string_tuple(markers['paths'])

    cache = payload['cache']
    raw_env = cache['env_enable']
    if not isinstance(raw_env, str):
        raise TypeError(f'Expected env_enable str, got {type(raw_env).__name__}')
    NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV = raw_env.strip()

    raw_path_env = cache['env_path']
    if not isinstance(raw_path_env, str):
        raise TypeError(f'Expected env_path str, got {type(raw_path_env).__name__}')
    NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV = raw_path_env.strip()

    NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION = _as_positive_int(cache['version'])
    raw_default_path = cache['default_path']
    if not isinstance(raw_default_path, str):
        raise TypeError(f'Expected default_path str, got {type(raw_default_path).__name__}')
    NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH = normalize_rel_path(raw_default_path)


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=NONCANONICAL_ARTIFACT_PATHS_POLICY_ENV,
    default_rel=NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
