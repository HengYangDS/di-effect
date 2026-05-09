"""Layout policy scope surfaces.

Responsibility: declare repo-relative surface paths that make layout checks require full scans.
Usage: import from scope target-selection helpers before building layout policy commands.
Boundary: path contracts only; no filesystem inspection or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import FrozenSet
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

MODULE_LAYOUT_FULL_SCAN_PATHS: FrozenSet[str] = frozenset(
    {
        'rules/lint/module_layout.schema.json',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/module_layout.py',
    }
)
MODULE_LAYOUT_FULL_SCAN_PREFIXES: Tuple[str, ...] = (
    'packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/',
)
