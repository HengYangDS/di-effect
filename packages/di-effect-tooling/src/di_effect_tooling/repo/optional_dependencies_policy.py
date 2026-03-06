"""Optional dependencies policy helpers.

Responsibility: Load optional dependency governance rules from policy TOML.
Usage: Import constants in optional dependency checks.
Boundary: Parse policy file with strict validation.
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

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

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

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_ignore_unused(raw: object) -> Dict[str, Tuple[str, ...]]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        row = cast(Dict[str, object], item)
        package = row['package']
        deps = row['deps']
        if not isinstance(package, str) or not isinstance(deps, list):
            raise TypeError('ignore_unused row must contain package:str and deps:list[str]')
        package_name = package.strip()
        if not package_name:
            raise ValueError('ignore_unused.package must be non-empty')
        dep_tokens = []
        for dep in deps:
            if not isinstance(dep, str):
                raise TypeError(f'Expected deps entries to be str, got {type(dep).__name__}')
            token = dep.strip()
            if token:
                dep_tokens.append(token)
        parsed[package_name] = tuple(dep_tokens)
    return parsed


def _compile_usage_pattern(pattern: str) -> Pattern[str]:
    return re.compile(pattern)


def _apply_payload(payload: dict) -> None:
    global OPTIONAL_DEPENDENCIES_USAGE_REGEX  # noqa: PLW0603
    global OPTIONAL_DEPENDENCIES_USAGE_PATTERN  # noqa: PLW0603
    global OPTIONAL_DEPENDENCIES_IGNORE_UNUSED  # noqa: PLW0603

    scan = payload['scan']
    raw_regex = scan['optional_usage_regex']
    if not isinstance(raw_regex, str):
        raise TypeError(f'Expected optional_usage_regex str, got {type(raw_regex).__name__}')
    OPTIONAL_DEPENDENCIES_USAGE_REGEX = raw_regex.strip()
    OPTIONAL_DEPENDENCIES_USAGE_PATTERN = _compile_usage_pattern(OPTIONAL_DEPENDENCIES_USAGE_REGEX)

    OPTIONAL_DEPENDENCIES_IGNORE_UNUSED = _parse_ignore_unused(payload['ignore_unused'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=OPTIONAL_DEPENDENCIES_POLICY_ENV,
    default_rel=OPTIONAL_DEPENDENCIES_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
