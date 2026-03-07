"""Path-resolution wrapper policy helpers.

Responsibility: Load path-resolution wrapper guardrails from policy TOML.
Usage: Import constants in wrapper-regression checks.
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
    'PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS',
    'PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS',
    'PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST',
    'PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH',
    'PATH_RESOLUTION_WRAPPER_POLICY_ENV',
    'PATH_RESOLUTION_WRAPPER_POLICY_PATH',
    'PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES',
    'PATH_RESOLUTION_WRAPPER_SCAN_ROOTS',
    'PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

PATH_RESOLUTION_WRAPPER_POLICY_ENV = 'DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH'
PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/path_resolution_wrappers.toml'
)
PATH_RESOLUTION_WRAPPER_POLICY_PATH = PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH.as_posix()
PATH_RESOLUTION_WRAPPER_SCAN_ROOTS: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS: Tuple[str, ...] = ()
PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST = True

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object, *, normalize_paths: bool = False) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): Normalize values as repo-relative paths.

    Returns:
        Tuple[str, ...]: Normalized non-empty string values.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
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


def _parse_allowed_wrappers(raw: object) -> Tuple[str, ...]:
    """Parse wrapper entries in ``path:function_name`` format.

    Args:
        raw (object): Raw allowlist payload.

    Returns:
        Tuple[str, ...]: Normalized wrapper allowlist entries.

    Raises:
        TypeError: If payload shape is not ``list[str]``.
        ValueError: If an entry is malformed or empty.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    wrappers = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if not token:
            continue
        if ':' not in token:
            raise ValueError('allowed_wrappers entries must use path:function_name format')
        raw_path, raw_name = token.split(':', 1)
        path_token = normalize_rel_path(raw_path)
        name_token = raw_name.strip()
        if not path_token or not name_token:
            raise ValueError('allowed_wrappers entries require non-empty path and function name')
        entry = '{0}:{1}'.format(path_token, name_token)
        if entry in seen:
            continue
        wrappers.append(entry)
        seen.add(entry)
    return tuple(wrappers)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PATH_RESOLUTION_WRAPPER_SCAN_ROOTS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS  # noqa: PLW0603
    global PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST  # noqa: PLW0603

    scan = payload['scan']
    PATH_RESOLUTION_WRAPPER_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        normalize_paths=True,
    )
    PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES = _as_string_tuple(scan['suffixes'])
    PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS = _as_string_tuple(
        scan['exclude_paths'],
        normalize_paths=True,
    )

    rules = payload['rules']
    PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES = _as_string_tuple(rules['resolver_function_names'])
    PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS = _parse_allowed_wrappers(rules['allowed_wrappers'])
    PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST = bool(rules['fail_on_stale_allowlist'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PATH_RESOLUTION_WRAPPER_POLICY_ENV,
    default_rel=PATH_RESOLUTION_WRAPPER_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)  # type: ignore[func-returns-value]
