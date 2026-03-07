"""Script private-access policy helpers.

Responsibility: Load script private-access guardrails from policy TOML.
Usage: Import constants in script private-access checks.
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
    'SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS',
    'SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS',
    'SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST',
    'SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH',
    'SCRIPT_PRIVATE_ACCESS_POLICY_ENV',
    'SCRIPT_PRIVATE_ACCESS_POLICY_PATH',
    'SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS',
    'SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES',
]

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_PRIVATE_ACCESS_POLICY_ENV = 'DI_EFFECT_SCRIPT_PRIVATE_ACCESS_POLICY_PATH'
SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/script_private_access.toml')
SCRIPT_PRIVATE_ACCESS_POLICY_PATH = SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH.as_posix()
SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS: Tuple[str, ...] = ()
SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST = True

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


def _parse_allowed_pairs(raw: object) -> Tuple[str, ...]:
    """Parse allowlist entries in ``path|import_target`` format.

    Args:
        raw (object): Raw allowlist payload.

    Returns:
        Tuple[str, ...]: Normalized allowlist entries.

    Raises:
        TypeError: If payload shape is not ``list[str]``.
        ValueError: If an entry is malformed or empty.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    pairs = []
    seen = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if not token:
            continue
        if '|' not in token:
            raise ValueError('allowed_pairs entries must use path|module format')
        raw_path, raw_target = token.split('|', 1)
        path_token = normalize_rel_path(raw_path)
        target_token = raw_target.strip()
        if not path_token or not target_token:
            raise ValueError('allowed_pairs entries require non-empty path and module')
        pair = '{0}|{1}'.format(path_token, target_token)
        if pair in seen:
            continue
        pairs.append(pair)
        seen.add(pair)
    return tuple(pairs)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS  # noqa: PLW0603
    global SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST  # noqa: PLW0603

    scan = payload['scan']
    SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS = _as_string_tuple(
        scan['roots'],
        normalize_paths=True,
    )
    SCRIPT_PRIVATE_ACCESS_SCAN_SUFFIXES = _as_string_tuple(scan['suffixes'])
    SCRIPT_PRIVATE_ACCESS_EXCLUDE_PATHS = _as_string_tuple(
        scan['exclude_paths'],
        normalize_paths=True,
    )

    rules = payload['rules']
    SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS = _parse_allowed_pairs(rules['allowed_pairs'])
    SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST = bool(rules['fail_on_stale_allowlist'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=SCRIPT_PRIVATE_ACCESS_POLICY_ENV,
    default_rel=SCRIPT_PRIVATE_ACCESS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)  # type: ignore[func-returns-value]
