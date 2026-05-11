"""Compat/import-related policy scope surfaces.

Responsibility: declare repo-relative surface paths that govern portability-import policy scope.
Usage: import from scope change-flag and target-selection helpers.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import FrozenSet
from typing import Tuple

from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH,
)
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_POLICY_PATH
from di_effect_tooling.repo.runtime.surface_registry.projection import surface_module_source_path

# ============================================================================
# Types and Constants
# ============================================================================

COMPAT_IMPORTS_EXTRA_TARGETS: Tuple[str, ...] = tuple(
    Path(item).as_posix() for item in PY36_COMPAT_EXTRA_ROOTS
)
COMPAT_IMPORTS_SCOPE_PATHS: FrozenSet[str] = frozenset(
    {
        PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH,
        PY36_COMPAT_POLICY_PATH,
        'packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/capability_authority_policy.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/py36.py',
        surface_module_source_path('di_effect_tooling.repo.policy.checks.cli.imports.portability'),
    }
)
COMPAT_IMPORTS_FULL_SCAN_PATHS: FrozenSet[str] = COMPAT_IMPORTS_SCOPE_PATHS
