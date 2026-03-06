"""Noncanonical artifact path policy helpers.

Responsibility: Load noncanonical artifact markers and cache settings from policy TOML.
Usage: Import constants in noncanonical artifact path checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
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

_DEFAULT_MARKERS = ()
_DEFAULT_CACHE_ENV = ''
_DEFAULT_CACHE_PATH_ENV = ''
_DEFAULT_CACHE_VERSION = 1
_DEFAULT_CACHE_PATH = ''

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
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
        token = normalize_rel_path(item)
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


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


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global NONCANONICAL_ARTIFACT_PATHS_MARKERS  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION  # noqa: PLW0603
    global NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH  # noqa: PLW0603

    markers = payload.get('markers')
    if isinstance(markers, dict):
        NONCANONICAL_ARTIFACT_PATHS_MARKERS = _as_string_tuple(
            markers.get('paths'),
            fallback=_DEFAULT_MARKERS,
        )

    cache = payload.get('cache')
    if isinstance(cache, dict):
        raw_env = cache.get('env_enable')
        if isinstance(raw_env, str) and raw_env.strip():
            NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV = raw_env.strip()
        raw_path_env = cache.get('env_path')
        if isinstance(raw_path_env, str) and raw_path_env.strip():
            NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV = raw_path_env.strip()
        NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION = _as_positive_int(
            cache.get('version'),
            fallback=_DEFAULT_CACHE_VERSION,
        )
        raw_default_path = cache.get('default_path')
        if isinstance(raw_default_path, str):
            token = normalize_rel_path(raw_default_path)
            if token:
                NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH = token


# ============================================================================
# Module State
# ============================================================================

NONCANONICAL_ARTIFACT_PATHS_MARKERS = tuple(_DEFAULT_MARKERS)
NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV = _DEFAULT_CACHE_ENV
NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV = _DEFAULT_CACHE_PATH_ENV
NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION = _DEFAULT_CACHE_VERSION
NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH = _DEFAULT_CACHE_PATH

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=NONCANONICAL_ARTIFACT_PATHS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_MARKERS = NONCANONICAL_ARTIFACT_PATHS_MARKERS
_DEFAULT_CACHE_ENV = NONCANONICAL_ARTIFACT_PATHS_CACHE_ENV
_DEFAULT_CACHE_PATH_ENV = NONCANONICAL_ARTIFACT_PATHS_CACHE_PATH_ENV
_DEFAULT_CACHE_VERSION = NONCANONICAL_ARTIFACT_PATHS_CACHE_VERSION
_DEFAULT_CACHE_PATH = NONCANONICAL_ARTIFACT_PATHS_DEFAULT_CACHE_PATH

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=NONCANONICAL_ARTIFACT_PATHS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
