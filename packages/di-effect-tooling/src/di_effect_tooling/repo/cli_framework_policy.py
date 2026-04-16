"""CLI framework policy helpers.

Responsibility: Load CLI framework scan defaults from policy TOML.
Usage: Import constants in CLI framework checks.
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
    'CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES',
    'CLI_FRAMEWORK_DEFAULT_PATHS',
    'CLI_FRAMEWORK_EXCLUDED_DIRS',
    'CLI_FRAMEWORK_POLICY_DEFAULT_PATH',
    'CLI_FRAMEWORK_POLICY_ENV',
    'CLI_FRAMEWORK_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_FRAMEWORK_POLICY_ENV = 'DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH'
CLI_FRAMEWORK_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/cli_framework.toml')
CLI_FRAMEWORK_POLICY_PATH = CLI_FRAMEWORK_POLICY_DEFAULT_PATH.as_posix()

CLI_FRAMEWORK_DEFAULT_PATHS = None  # type: object
CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES = None  # type: object
CLI_FRAMEWORK_EXCLUDED_DIRS = None  # type: object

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
        raw (object): Raw list-like payload.
        normalize_paths (bool): Normalize entries as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.

    Raises:
        TypeError: Raised when the payload is not a list of strings.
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


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global CLI_FRAMEWORK_DEFAULT_PATHS  # noqa: PLW0603
    global CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES  # noqa: PLW0603
    global CLI_FRAMEWORK_EXCLUDED_DIRS  # noqa: PLW0603

    scan = payload['scan']
    CLI_FRAMEWORK_DEFAULT_PATHS = _as_string_tuple(
        scan['default_paths'],
        normalize_paths=True,
    )
    CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES = _as_string_tuple(
        scan['adapter_enforced_prefixes'],
        normalize_paths=True,
    )
    CLI_FRAMEWORK_EXCLUDED_DIRS = _as_string_tuple(
        scan['excluded_dirs'],
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=CLI_FRAMEWORK_POLICY_ENV,
    default_rel=CLI_FRAMEWORK_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
