"""Package ``__init__`` boundary policy helpers.

Responsibility: Load package ``__init__`` boundary rules from policy TOML.
Usage: Import constants in package-init boundary checks.
Boundary: Parse tracked policy only; no repository scanning.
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
    'PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS',
    'PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR',
    'PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL',
    'PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS',
    'PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS',
    'PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH',
    'PACKAGE_INIT_BOUNDARIES_POLICY_ENV',
    'PACKAGE_INIT_BOUNDARIES_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_INIT_BOUNDARIES_POLICY_ENV = 'DI_EFFECT_PACKAGE_INIT_BOUNDARIES_POLICY_PATH'
PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/package_init_boundaries.toml'
)
PACKAGE_INIT_BOUNDARIES_POLICY_PATH = PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH.as_posix()

PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS = ()  # type: Tuple[str, ...]
PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS = True
PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS = True
PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR = True
PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL = True

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Convert a raw list into a normalized string tuple.

    Args:
        raw (object): Raw list-like payload to validate and normalize.
        normalize_paths (bool): Normalize entries as repository-relative paths when True.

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


def _as_bool(raw: object, *, field: str) -> bool:
    """Convert one raw TOML field into bool.

    Args:
        raw (object): Raw field value loaded from the policy payload.
        field (str): Fully-qualified field name for error reporting.

    Returns:
        bool: Normalized boolean policy value.

    Raises:
        TypeError: Raised when the payload value is not a boolean.
    """
    if not isinstance(raw, bool):
        raise TypeError(f'Expected {field} bool, got {type(raw).__name__}')
    return raw


def _apply_payload(payload: dict) -> None:
    """Apply one loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS  # noqa: PLW0603
    global PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS  # noqa: PLW0603
    global PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS  # noqa: PLW0603
    global PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR  # noqa: PLW0603
    global PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL  # noqa: PLW0603

    scan = payload['scan']
    PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS = _as_string_tuple(
        scan['exempt_paths'],
        normalize_paths=True,
    )

    rules = payload['rules']
    PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS = _as_bool(
        rules['forbid_same_package_imports'],
        field='rules.forbid_same_package_imports',
    )
    PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS = _as_bool(
        rules['forbid_public_definitions'],
        field='rules.forbid_public_definitions',
    )
    PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR = _as_bool(
        rules['forbid_module_getattr'],
        field='rules.forbid_module_getattr',
    )
    PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL = _as_bool(
        rules['forbid_nonempty_all'],
        field='rules.forbid_nonempty_all',
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PACKAGE_INIT_BOUNDARIES_POLICY_ENV,
    default_rel=PACKAGE_INIT_BOUNDARIES_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
