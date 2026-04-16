"""Markdown lint policy helpers.

Responsibility: Load markdown lint defaults from policy TOML.
Usage: Import constants in markdown lint checks.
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
    'MARKDOWN_LINT_CACHE_ENABLE_ENV',
    'MARKDOWN_LINT_CACHE_PATH_ENV',
    'MARKDOWN_LINT_CACHE_VERSION',
    'MARKDOWN_LINT_DEFAULT_CACHE_PATH',
    'MARKDOWN_LINT_LEGACY_CONFIGS',
    'MARKDOWN_LINT_NPX_PACKAGE',
    'MARKDOWN_LINT_POLICY_DEFAULT_PATH',
    'MARKDOWN_LINT_POLICY_ENV',
    'MARKDOWN_LINT_POLICY_PATH',
    'MARKDOWN_LINT_SCOPED_OUTPUT_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

MARKDOWN_LINT_POLICY_ENV = 'DI_EFFECT_MARKDOWN_LINT_POLICY_PATH'
MARKDOWN_LINT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/markdown_lint.toml')
MARKDOWN_LINT_POLICY_PATH = MARKDOWN_LINT_POLICY_DEFAULT_PATH.as_posix()

MARKDOWN_LINT_NPX_PACKAGE = None  # type: object
MARKDOWN_LINT_CACHE_ENABLE_ENV = None  # type: object
MARKDOWN_LINT_CACHE_PATH_ENV = None  # type: object
MARKDOWN_LINT_DEFAULT_CACHE_PATH = None  # type: object
MARKDOWN_LINT_CACHE_VERSION = None  # type: object
MARKDOWN_LINT_LEGACY_CONFIGS = None  # type: object
MARKDOWN_LINT_SCOPED_OUTPUT_PATH = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_required_string(raw: object, *, label: str, normalize_path: bool = False) -> str:
    """Return normalized required string from policy payload.

    Args:
        raw (object): Input raw.
        label (str): Input label.
        normalize_path (bool): Input normalize path.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected {label} str, got {type(raw).__name__}')
    token = normalize_rel_path(raw) if normalize_path else raw.strip()
    if not token:
        raise ValueError(f'{label} must be non-empty')
    return token


def _as_string_tuple(raw: object, *, label: str, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Return normalized tuple of strings from a TOML list.

    Args:
        raw (object): Input raw.
        label (str): Input label.
        normalize_paths (bool): Input normalize paths.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected {label} list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected {label} list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _as_required_int(raw: object, *, label: str) -> int:
    """Return required non-negative integer from policy payload.

    Args:
        raw (object): Input raw.
        label (str): Input label.

    Returns:
        int: Computed result.

    Raises:
        TypeError: Raised when the operation fails.
        ValueError: Raised when the operation fails.
    """
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise TypeError(f'Expected {label} int, got {type(raw).__name__}')
    if raw < 0:
        raise ValueError(f'{label} must be non-negative')
    return raw


def _apply_payload(payload: dict) -> None:
    """Apply policy payload values into module constants.

    Args:
        payload (dict): Input payload.
    """
    global MARKDOWN_LINT_NPX_PACKAGE  # noqa: PLW0603
    global MARKDOWN_LINT_CACHE_ENABLE_ENV  # noqa: PLW0603
    global MARKDOWN_LINT_CACHE_PATH_ENV  # noqa: PLW0603
    global MARKDOWN_LINT_DEFAULT_CACHE_PATH  # noqa: PLW0603
    global MARKDOWN_LINT_CACHE_VERSION  # noqa: PLW0603
    global MARKDOWN_LINT_LEGACY_CONFIGS  # noqa: PLW0603
    global MARKDOWN_LINT_SCOPED_OUTPUT_PATH  # noqa: PLW0603

    tool = payload['tool']
    MARKDOWN_LINT_NPX_PACKAGE = _as_required_string(
        tool['npx_package'],
        label='tool.npx_package',
    )

    cache = payload['cache']
    MARKDOWN_LINT_CACHE_ENABLE_ENV = _as_required_string(
        cache['enable_env'],
        label='cache.enable_env',
    )
    MARKDOWN_LINT_CACHE_PATH_ENV = _as_required_string(
        cache['path_env'],
        label='cache.path_env',
    )
    MARKDOWN_LINT_DEFAULT_CACHE_PATH = _as_required_string(
        cache['default_path'],
        label='cache.default_path',
        normalize_path=True,
    )
    MARKDOWN_LINT_CACHE_VERSION = _as_required_int(
        cache['version'],
        label='cache.version',
    )

    scan = payload['scan']
    MARKDOWN_LINT_LEGACY_CONFIGS = _as_string_tuple(
        scan['legacy_config_paths'],
        label='scan.legacy_config_paths',
        normalize_paths=True,
    )

    scoped = payload['scoped']
    MARKDOWN_LINT_SCOPED_OUTPUT_PATH = _as_required_string(
        scoped['output_path'],
        label='scoped.output_path',
        normalize_path=True,
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=MARKDOWN_LINT_POLICY_ENV,
    default_rel=MARKDOWN_LINT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
