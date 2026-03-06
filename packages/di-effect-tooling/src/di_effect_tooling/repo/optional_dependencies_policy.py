"""Optional dependencies policy helpers.

Responsibility: Load optional dependency governance rules from policy TOML.
Usage: Import constants in optional dependency checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Pattern
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OPTIONAL_DEPENDENCIES_IGNORE_UNUSED',
    'OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH',
    'OPTIONAL_DEPENDENCIES_POLICY_ENV',
    'OPTIONAL_DEPENDENCIES_POLICY_PATH',
    'OPTIONAL_DEPENDENCIES_USAGE_PATTERN',
    'OPTIONAL_DEPENDENCIES_USAGE_REGEX',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPTIONAL_DEPENDENCIES_POLICY_ENV = 'DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH'
OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/optional_dependencies.toml')
OPTIONAL_DEPENDENCIES_POLICY_PATH = OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_USAGE_REGEX = ''
_DEFAULT_IGNORE_UNUSED: Dict[str, Tuple[str, ...]] = {}

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_ignore_unused(raw: object) -> Dict[str, Tuple[str, ...]]:
    """Parse ignore-unused table rows.

    Args:
        raw (object): Raw ``[[ignore_unused]]`` payload.

    Returns:
        Dict[str, Tuple[str, ...]]: Parsed package-to-dependency map.
    """
    if not isinstance(raw, list):
        return dict(_DEFAULT_IGNORE_UNUSED)
    parsed: Dict[str, Tuple[str, ...]] = {}
    for item in raw:
        if not isinstance(item, dict):
            continue
        row = cast(Dict[str, object], item)
        package = row.get('package')
        deps = row.get('deps')
        if not isinstance(package, str) or not isinstance(deps, list):
            continue
        package_name = package.strip()
        if not package_name:
            continue
        dep_tokens = []
        for dep in deps:
            if not isinstance(dep, str):
                continue
            token = dep.strip()
            if token:
                dep_tokens.append(token)
        if dep_tokens:
            parsed[package_name] = tuple(dep_tokens)
    return parsed if parsed else dict(_DEFAULT_IGNORE_UNUSED)


def _compile_usage_pattern(pattern: str) -> Pattern[str]:
    """Compile optional usage regex with fallback.

    Args:
        pattern (str): Candidate regex pattern.

    Returns:
        Pattern[str]: Compiled regex.
    """
    try:
        return re.compile(pattern)
    except re.error:
        return re.compile(_DEFAULT_USAGE_REGEX)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global OPTIONAL_DEPENDENCIES_USAGE_REGEX  # noqa: PLW0603
    global OPTIONAL_DEPENDENCIES_USAGE_PATTERN  # noqa: PLW0603
    global OPTIONAL_DEPENDENCIES_IGNORE_UNUSED  # noqa: PLW0603

    scan = payload.get('scan')
    if isinstance(scan, dict):
        raw_regex = scan.get('optional_usage_regex')
        if isinstance(raw_regex, str) and raw_regex.strip():
            OPTIONAL_DEPENDENCIES_USAGE_REGEX = raw_regex.strip()
            OPTIONAL_DEPENDENCIES_USAGE_PATTERN = _compile_usage_pattern(
                OPTIONAL_DEPENDENCIES_USAGE_REGEX
            )

    OPTIONAL_DEPENDENCIES_IGNORE_UNUSED = _parse_ignore_unused(payload.get('ignore_unused'))


# ============================================================================
# Module State
# ============================================================================

OPTIONAL_DEPENDENCIES_USAGE_REGEX = _DEFAULT_USAGE_REGEX
OPTIONAL_DEPENDENCIES_USAGE_PATTERN = re.compile(OPTIONAL_DEPENDENCIES_USAGE_REGEX)
OPTIONAL_DEPENDENCIES_IGNORE_UNUSED: Dict[str, Tuple[str, ...]] = dict(_DEFAULT_IGNORE_UNUSED)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_USAGE_REGEX = OPTIONAL_DEPENDENCIES_USAGE_REGEX
_DEFAULT_IGNORE_UNUSED = OPTIONAL_DEPENDENCIES_IGNORE_UNUSED

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=OPTIONAL_DEPENDENCIES_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
