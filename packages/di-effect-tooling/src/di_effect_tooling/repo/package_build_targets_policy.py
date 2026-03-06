"""Package build targets policy helpers.

Responsibility: Load expected Hatch wheel include/source rules from policy TOML.
Usage: Import constants in package build target checks.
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

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX',
    'PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES',
    'PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH',
    'PACKAGE_BUILD_TARGETS_POLICY_ENV',
    'PACKAGE_BUILD_TARGETS_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

PACKAGE_BUILD_TARGETS_POLICY_ENV = 'DI_EFFECT_PACKAGE_BUILD_TARGETS_POLICY_PATH'
PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/package_build_targets.toml')
PACKAGE_BUILD_TARGETS_POLICY_PATH = PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_EXPECTED_SOURCES = ()
_DEFAULT_INCLUDE_PREFIX = ''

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
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES  # noqa: PLW0603
    global PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX  # noqa: PLW0603

    wheel = payload.get('wheel')
    if not isinstance(wheel, dict):
        return
    PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES = _as_string_tuple(
        wheel.get('expected_sources'),
        fallback=_DEFAULT_EXPECTED_SOURCES,
    )
    raw_prefix = wheel.get('include_prefix')
    if isinstance(raw_prefix, str) and raw_prefix.strip():
        PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX = raw_prefix.strip()


# ============================================================================
# Module State
# ============================================================================

PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES = tuple(_DEFAULT_EXPECTED_SOURCES)
PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX = _DEFAULT_INCLUDE_PREFIX

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_EXPECTED_SOURCES = PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES
_DEFAULT_INCLUDE_PREFIX = PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=PACKAGE_BUILD_TARGETS_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
