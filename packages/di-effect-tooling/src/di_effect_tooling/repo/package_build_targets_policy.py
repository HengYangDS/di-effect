"""Package build targets policy helpers.

Responsibility: Load expected Hatch wheel include/source rules from policy TOML.
Usage: Import constants in package build target checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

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

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(raw: object) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES  # noqa: PLW0603
    global PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX  # noqa: PLW0603

    wheel = payload['wheel']
    PACKAGE_BUILD_TARGETS_EXPECTED_SOURCES = _as_string_tuple(
        wheel['expected_sources'],
    )
    raw_prefix = wheel['include_prefix']
    if not isinstance(raw_prefix, str):
        raise TypeError(f'Expected wheel.include_prefix str, got {type(raw_prefix).__name__}')
    PACKAGE_BUILD_TARGETS_EXPECTED_INCLUDE_PREFIX = raw_prefix.strip()


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=PACKAGE_BUILD_TARGETS_POLICY_ENV,
    default_rel=PACKAGE_BUILD_TARGETS_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
