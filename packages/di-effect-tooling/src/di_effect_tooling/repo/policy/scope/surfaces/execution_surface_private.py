"""Execution-surface-private-access policy scope surfaces.

Responsibility: declare repo-relative surface paths that govern execution-surface-private-access scope.
Usage: import from scope change-flag and target-selection helpers.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import FrozenSet
from typing import Tuple

from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS as EXECUTION_SURFACE_PRIVATE_ACCESS_SOURCE_EXTENSIONLESS_PATHS,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH,
)
from di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access import (
    EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS as EXECUTION_SURFACE_PRIVATE_ACCESS_SOURCE_SCAN_ROOTS,
)

# ============================================================================
# Types and Constants
# ============================================================================

EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS: Tuple[str, ...] = tuple(
    Path(item).as_posix() for item in EXECUTION_SURFACE_PRIVATE_ACCESS_SOURCE_SCAN_ROOTS
)
EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS: FrozenSet[str] = frozenset(
    Path(item).as_posix() for item in EXECUTION_SURFACE_PRIVATE_ACCESS_SOURCE_EXTENSIONLESS_PATHS
)
EXECUTION_SURFACE_PRIVATE_ACCESS_SCOPE_PATHS: FrozenSet[str] = frozenset(
    {
        EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/surface_private_access.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/execution_surface_private_access.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/boundaries/execution_surface_private_access.py',
    }
)
EXECUTION_SURFACE_PRIVATE_ACCESS_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/execution_surface_private_access.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/boundaries/execution_surface_private_access.py',
    }
)

# ============================================================================
# Public API
# ============================================================================


def is_execution_surface_private_access_package_entrypoint_path(path: str) -> bool:
    """Return whether one path is a package-owned Python entrypoint surface."""
    rel = Path(path).as_posix()
    if not rel.startswith('packages/') or not rel.endswith('/__main__.py'):
        return False
    parts = Path(rel).parts
    if 'src' not in parts:
        return False
    src_index = parts.index('src')
    return src_index < len(parts) - 2
