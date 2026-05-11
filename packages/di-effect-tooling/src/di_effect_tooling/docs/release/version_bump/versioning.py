"""Version resolution helpers for release documentation version bumps.

Responsibility: normalize semantic versions, resolve bump targets, and compute sortable semantic version keys.
Usage: import from the bump CLI or sibling version-bump modules.
Boundary: semantic version parsing only; no filesystem access or mutation logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_tooling.cli.runtime_support.entrypoint import CLIError

from .config import BUMP_LEVELS
from .config import SEMVER_RE

# ============================================================================
# Public API
# ============================================================================


def resolve_target(raw: str, *, current_version: str) -> str:
    """Return one resolved target version from one explicit version or bump level."""
    value = str(raw).strip()
    lowered = value.lower()
    if lowered in BUMP_LEVELS:
        return bump_version(current_version, lowered)
    return normalize_semver(value)


def normalize_semver(raw: str) -> str:
    """Return normalized semantic version text."""
    match = SEMVER_RE.fullmatch(str(raw).strip())
    if match is None:
        raise CLIError(
            'target must be semantic version X.Y.Z or one of patch, minor, major',
            exit_code=2,
        )
    return match.group(1)


def bump_version(current_version: str, level: str) -> str:
    """Return one incremented semantic version."""
    major, minor, patch = semver_key(current_version)
    if level == 'patch':
        patch += 1
    elif level == 'minor':
        minor += 1
        patch = 0
    elif level == 'major':
        major += 1
        minor = 0
        patch = 0
    else:  # pragma: no cover - guarded by CLI and resolve_target
        message = f'unsupported bump level: {level}'
        raise CLIError(message, exit_code=2)
    return f'{major}.{minor}.{patch}'


def semver_key(version: str) -> Tuple[int, int, int]:
    """Return sortable semantic-version components."""
    normalized = normalize_semver(version)
    major, minor, patch = normalized.split('.')
    return (int(major), int(minor), int(patch))
