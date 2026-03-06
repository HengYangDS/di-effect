"""Diff coverage policy helpers.

Responsibility: Load diff coverage defaults and ignore prefixes from policy TOML.
Usage: Import constants in diff coverage checks.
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

_DEFAULT_COVERAGE_JSON = ''
_DEFAULT_HEAD = ''
_DEFAULT_FAIL_UNDER = 1.0
_DEFAULT_SHOW_MISSING = False
_DEFAULT_IGNORED_PREFIXES = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string(raw: object, *, fallback: str) -> str:
    """Return non-empty string value with fallback.

    Args:
        raw (object): Raw string-like payload.
        fallback (str): Default value when parsing fails.

    Returns:
        str: Parsed non-empty string or fallback.
    """
    if not isinstance(raw, str):
        return fallback
    token = raw.strip()
    return token if token else fallback


def _as_float(raw: object, *, fallback: float) -> float:
    """Return float value with fallback.

    Args:
        raw (object): Raw numeric payload.
        fallback (float): Default value when parsing fails.

    Returns:
        float: Parsed float or fallback.
    """
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        try:
            return float(raw.strip())
        except ValueError:
            return fallback
    return fallback


def _as_bool(raw: object, *, fallback: bool) -> bool:
    """Return bool value with fallback.

    Args:
        raw (object): Raw boolean payload.
        fallback (bool): Default value when parsing fails.

    Returns:
        bool: Parsed boolean or fallback.
    """
    if isinstance(raw, bool):
        return raw
    return fallback


def _as_prefix_tuple(raw: object, *, fallback: Sequence[str]) -> Tuple[str, ...]:
    """Convert raw list into normalized prefix tuple.

    Args:
        raw (object): Raw list-like payload.
        fallback (Sequence[str]): Default prefixes when parsing fails.

    Returns:
        Tuple[str, ...]: Normalized prefix tuple with trailing slashes.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item)
        if token and not token.endswith('/'):
            token = token + '/'
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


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

    defaults = payload.get('defaults')
    if isinstance(defaults, dict):
        DIFF_COVERAGE_DEFAULT_COVERAGE_JSON = _as_string(
            defaults.get('coverage_json'),
            fallback=_DEFAULT_COVERAGE_JSON,
        )
        DIFF_COVERAGE_DEFAULT_HEAD = _as_string(
            defaults.get('head'),
            fallback=_DEFAULT_HEAD,
        )
        DIFF_COVERAGE_DEFAULT_FAIL_UNDER = _as_float(
            defaults.get('fail_under'),
            fallback=_DEFAULT_FAIL_UNDER,
        )
        DIFF_COVERAGE_DEFAULT_SHOW_MISSING = _as_bool(
            defaults.get('show_missing'),
            fallback=_DEFAULT_SHOW_MISSING,
        )

    coverage = payload.get('coverage')
    if isinstance(coverage, dict):
        DIFF_COVERAGE_IGNORED_PREFIXES = _as_prefix_tuple(
            coverage.get('ignored_prefixes'),
            fallback=_DEFAULT_IGNORED_PREFIXES,
        )


# ============================================================================
# Module State
# ============================================================================

DIFF_COVERAGE_DEFAULT_COVERAGE_JSON = _DEFAULT_COVERAGE_JSON
DIFF_COVERAGE_DEFAULT_HEAD = _DEFAULT_HEAD
DIFF_COVERAGE_DEFAULT_FAIL_UNDER = _DEFAULT_FAIL_UNDER
DIFF_COVERAGE_DEFAULT_SHOW_MISSING = _DEFAULT_SHOW_MISSING
DIFF_COVERAGE_IGNORED_PREFIXES = tuple(_DEFAULT_IGNORED_PREFIXES)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=DIFF_COVERAGE_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_COVERAGE_JSON = DIFF_COVERAGE_DEFAULT_COVERAGE_JSON
_DEFAULT_HEAD = DIFF_COVERAGE_DEFAULT_HEAD
_DEFAULT_FAIL_UNDER = DIFF_COVERAGE_DEFAULT_FAIL_UNDER
_DEFAULT_SHOW_MISSING = DIFF_COVERAGE_DEFAULT_SHOW_MISSING
_DEFAULT_IGNORED_PREFIXES = DIFF_COVERAGE_IGNORED_PREFIXES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=DIFF_COVERAGE_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
