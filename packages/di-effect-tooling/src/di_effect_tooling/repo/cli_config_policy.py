"""CLI config check policy helpers.

Responsibility: Load CLI config check defaults from policy TOML.
Usage: Import constants in CLI config check scripts.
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
    'CLI_CONFIG_CACHE_ENABLE_ENV',
    'CLI_CONFIG_CACHE_PATH_ENV',
    'CLI_CONFIG_CACHE_VERSION',
    'CLI_CONFIG_DEFAULT_CACHE_PATH',
    'CLI_CONFIG_DOC_PATH',
    'CLI_CONFIG_ENTRYPOINT_TOKENS',
    'CLI_CONFIG_POLICY_DEFAULT_PATH',
    'CLI_CONFIG_POLICY_ENV',
    'CLI_CONFIG_POLICY_PATH',
    'CLI_CONFIG_REQUIRED_TOKENS',
    'CLI_CONFIG_SCRIPT_PATH_TOKEN',
]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_CONFIG_POLICY_ENV = 'DI_EFFECT_CLI_CONFIG_POLICY_PATH'
CLI_CONFIG_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/cli_config.toml')
CLI_CONFIG_POLICY_PATH = CLI_CONFIG_POLICY_DEFAULT_PATH.as_posix()

CLI_CONFIG_REQUIRED_TOKENS = None  # type: object
CLI_CONFIG_ENTRYPOINT_TOKENS = None  # type: object
CLI_CONFIG_SCRIPT_PATH_TOKEN = None  # type: object
CLI_CONFIG_DOC_PATH = None  # type: object
CLI_CONFIG_CACHE_ENABLE_ENV = None  # type: object
CLI_CONFIG_CACHE_PATH_ENV = None  # type: object
CLI_CONFIG_DEFAULT_CACHE_PATH = None  # type: object
CLI_CONFIG_CACHE_VERSION = None  # type: object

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


def _as_string_tuple(raw: object, *, label: str) -> Tuple[str, ...]:
    """Return normalized tuple of strings from a TOML list.

    Args:
        raw (object): Input raw.
        label (str): Input label.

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
        token = item.strip()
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
    global CLI_CONFIG_REQUIRED_TOKENS  # noqa: PLW0603
    global CLI_CONFIG_ENTRYPOINT_TOKENS  # noqa: PLW0603
    global CLI_CONFIG_SCRIPT_PATH_TOKEN  # noqa: PLW0603
    global CLI_CONFIG_DOC_PATH  # noqa: PLW0603
    global CLI_CONFIG_CACHE_ENABLE_ENV  # noqa: PLW0603
    global CLI_CONFIG_CACHE_PATH_ENV  # noqa: PLW0603
    global CLI_CONFIG_DEFAULT_CACHE_PATH  # noqa: PLW0603
    global CLI_CONFIG_CACHE_VERSION  # noqa: PLW0603

    rules = payload['rules']
    CLI_CONFIG_REQUIRED_TOKENS = _as_string_tuple(
        rules['required_tokens'],
        label='rules.required_tokens',
    )
    CLI_CONFIG_ENTRYPOINT_TOKENS = _as_string_tuple(
        rules['entrypoint_tokens'],
        label='rules.entrypoint_tokens',
    )
    CLI_CONFIG_SCRIPT_PATH_TOKEN = _as_required_string(
        rules['script_path_token'],
        label='rules.script_path_token',
    )
    CLI_CONFIG_DOC_PATH = _as_required_string(
        rules['doc_path'],
        label='rules.doc_path',
        normalize_path=True,
    )

    cache = payload['cache']
    CLI_CONFIG_CACHE_ENABLE_ENV = _as_required_string(
        cache['enable_env'],
        label='cache.enable_env',
    )
    CLI_CONFIG_CACHE_PATH_ENV = _as_required_string(
        cache['path_env'],
        label='cache.path_env',
    )
    CLI_CONFIG_DEFAULT_CACHE_PATH = _as_required_string(
        cache['default_path'],
        label='cache.default_path',
        normalize_path=True,
    )
    CLI_CONFIG_CACHE_VERSION = _as_required_int(
        cache['version'],
        label='cache.version',
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=CLI_CONFIG_POLICY_ENV,
    default_rel=CLI_CONFIG_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
