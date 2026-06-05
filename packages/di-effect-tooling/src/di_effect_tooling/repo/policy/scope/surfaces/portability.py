"""Portability-import policy scope surfaces.

Responsibility: declare repo-relative surface paths that govern portability-import policy scope.
Usage: import from scope change-flag and target-selection helpers.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH,
)
from di_effect_tooling.repo.runtime.surface_registry.projection import surface_module_source_path

# ============================================================================
# Types and Constants
# ============================================================================

PORTABILITY_IMPORTS_EXTRA_TARGETS: tuple[str, ...] = tuple(
    Path(item).as_posix() for item in ('examples', 'tools')
)
PORTABILITY_IMPORTS_SCOPE_PATHS: frozenset[str] = frozenset(
    {
        PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/capability_authority_policy.py',
        surface_module_source_path('di_effect_tooling.repo.policy.checks.cli.imports.portability'),
    }
)
PORTABILITY_IMPORTS_FULL_SCAN_PATHS: frozenset[str] = PORTABILITY_IMPORTS_SCOPE_PATHS
