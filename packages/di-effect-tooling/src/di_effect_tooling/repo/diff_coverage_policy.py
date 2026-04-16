"""Diff coverage policy helpers.

Responsibility: Load diff coverage defaults and ignore prefixes from policy TOML.
Usage: Import constants in diff coverage checks.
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
    'DIFF_COVERAGE_DEFAULT_COVERAGE_JSON',
    'DIFF_COVERAGE_DEFAULT_FAIL_UNDER',
    'DIFF_COVERAGE_DEFAULT_HEAD',
    'DIFF_COVERAGE_DEFAULT_SHOW_MISSING',
    'DIFF_COVERAGE_IGNORED_PREFIXES',
    'DIFF_COVERAGE_POLICY_DEFAULT_PATH',
    'DIFF_COVERAGE_POLICY_ENV',
    'DIFF_COVERAGE_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

DIFF_COVERAGE_POLICY_ENV = 'DI_EFFECT_DIFF_COVERAGE_POLICY_PATH'
DIFF_COVERAGE_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/diff_coverage.toml')
DIFF_COVERAGE_POLICY_PATH = DIFF_COVERAGE_POLICY_DEFAULT_PATH.as_posix()

DIFF_COVERAGE_DEFAULT_COVERAGE_JSON = None  # type: object
DIFF_COVERAGE_DEFAULT_HEAD = None  # type: object
DIFF_COVERAGE_DEFAULT_FAIL_UNDER = None  # type: object
DIFF_COVERAGE_DEFAULT_SHOW_MISSING = None  # type: object
DIFF_COVERAGE_IGNORED_PREFIXES = None  # type: object


def _as_string(raw: object) -> str:
    """Return non-empty string value with fallback.

    Args:
        raw (object): Raw string-like payload.

    Returns:
        str: Parsed non-empty string.

    Raises:
        TypeError: If the payload is not a string.
    """
    if not isinstance(raw, str):
        raise TypeError(f'Expected str, got {type(raw).__name__}')
    return raw.strip()


def _as_float(raw: object) -> float:
    """Return float value with fallback.

    Args:
        raw (object): Raw numeric payload.

    Returns:
        float: Parsed float.

    Raises:
        TypeError: If the payload is not float-like.
    """
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        return float(raw.strip())
    raise TypeError(f'Expected float-like value, got {type(raw).__name__}')


def _as_bool(raw: object) -> bool:
    """Return bool value with fallback.

    Args:
        raw (object): Raw boolean payload.

    Returns:
        bool: Parsed boolean.

    Raises:
        TypeError: If the payload is not a bool.
    """
    if isinstance(raw, bool):
        return raw
    raise TypeError(f'Expected bool, got {type(raw).__name__}')


def _as_prefix_tuple(raw: object) -> Tuple[str, ...]:
    """Convert raw list into normalized prefix tuple.

    Args:
        raw (object): Raw list-like payload.

    Returns:
        Tuple[str, ...]: Normalized prefix tuple with trailing slashes.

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
        if token and not token.endswith('/'):
            token = token + '/'
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global DIFF_COVERAGE_DEFAULT_COVERAGE_JSON  # noqa: PLW0603
    global DIFF_COVERAGE_DEFAULT_HEAD  # noqa: PLW0603
    global DIFF_COVERAGE_DEFAULT_FAIL_UNDER  # noqa: PLW0603
    global DIFF_COVERAGE_DEFAULT_SHOW_MISSING  # noqa: PLW0603
    global DIFF_COVERAGE_IGNORED_PREFIXES  # noqa: PLW0603

    defaults = payload['defaults']
    DIFF_COVERAGE_DEFAULT_COVERAGE_JSON = _as_string(defaults['coverage_json'])
    DIFF_COVERAGE_DEFAULT_HEAD = _as_string(defaults['head'])
    DIFF_COVERAGE_DEFAULT_FAIL_UNDER = _as_float(defaults['fail_under'])
    DIFF_COVERAGE_DEFAULT_SHOW_MISSING = _as_bool(defaults['show_missing'])

    coverage = payload['coverage']
    DIFF_COVERAGE_IGNORED_PREFIXES = _as_prefix_tuple(coverage['ignored_prefixes'])


_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=DIFF_COVERAGE_POLICY_ENV,
    default_rel=DIFF_COVERAGE_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
