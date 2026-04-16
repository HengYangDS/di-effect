"""BOM check policy helpers.

Responsibility: Load BOM check cache defaults from policy TOML.
Usage: Import constants in BOM check scripts.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BOM_CACHE_ENABLE_ENV',
    'BOM_CACHE_PATH_ENV',
    'BOM_CACHE_VERSION',
    'BOM_DEFAULT_CACHE_PATH',
    'BOM_POLICY_DEFAULT_PATH',
    'BOM_POLICY_ENV',
    'BOM_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

BOM_POLICY_ENV = 'DI_EFFECT_BOM_POLICY_PATH'
BOM_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/bom.toml')
BOM_POLICY_PATH = BOM_POLICY_DEFAULT_PATH.as_posix()

BOM_CACHE_ENABLE_ENV = None  # type: object
BOM_CACHE_PATH_ENV = None  # type: object
BOM_DEFAULT_CACHE_PATH = None  # type: object
BOM_CACHE_VERSION = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_required_string(raw: object, *, label: str, normalize_path: bool = False) -> str:
    """Return normalized required string from policy payload.

    Args:
        raw (object): Candidate policy value.
        label (str): Field label used in diagnostics.
        normalize_path (bool): Whether to normalize the value as a relative path.

    Returns:
        str: Normalized non-empty string value.

    Raises:
        TypeError: If ``raw`` is not a string.
        ValueError: If the normalized string is empty.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_required_int(raw: object, *, label: str) -> int:
    """Return required non-negative integer from policy payload.

    Args:
        raw (object): Candidate policy value.
        label (str): Field label used in diagnostics.

    Returns:
        int: Parsed integer value.

    Raises:
        TypeError: If ``raw`` is not an integer.
        ValueError: If ``raw`` is negative.
    """
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise TypeError(f'Expected {label} int, got {type(raw).__name__}')
    if raw < 0:
        raise ValueError(f'{label} must be non-negative')
    return raw


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants.

    Args:
        payload (dict): Parsed policy payload.
    """
    global BOM_CACHE_ENABLE_ENV  # noqa: PLW0603
    global BOM_CACHE_PATH_ENV  # noqa: PLW0603
    global BOM_DEFAULT_CACHE_PATH  # noqa: PLW0603
    global BOM_CACHE_VERSION  # noqa: PLW0603

    cache = payload['cache']
    BOM_CACHE_ENABLE_ENV = _as_required_string(
        cache['enable_env'],
        label='cache.enable_env',
    )
    BOM_CACHE_PATH_ENV = _as_required_string(
        cache['path_env'],
        label='cache.path_env',
    )
    BOM_DEFAULT_CACHE_PATH = _as_required_string(
        cache['default_path'],
        label='cache.default_path',
        normalize_path=True,
    )
    BOM_CACHE_VERSION = _as_required_int(cache['version'], label='cache.version')


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=BOM_POLICY_ENV,
    default_rel=BOM_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
