"""Issue-outcome convergence-shape category detection.

Responsibility: detect check modules that bypass their domain issue-report owner.
Usage: import `issue_outcome_category_records(...)` from the shape classifier.
Boundary: AST predicates for issue-outcome owner bypass only; reporting stays in shape modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_ISSUE_CHECK_OUTCOME_IMPORT = 'emit_issue_check_outcome'
_ISSUE_OUTCOME_OWNER_BYPASS_ROOTS = (
    '/docs/quality/',
    '/repo/policy/checks/cli/config/',
)
_ISSUE_OUTCOME_OWNER_BYPASS_OWNER_SUFFIXES = (
    '/docs/quality/scan_runtime.py',
    '/cli/reporting/checks/result/issues.py',
)

# ============================================================================
# Public API
# ============================================================================


def issue_outcome_category_records(rel: str, tree: ast.AST) -> Tuple[Tuple[str, bool], ...]:
    """Return issue-outcome convergence category records for one parsed module."""
    return (
        (
            'direct_issue_outcome_owner_bypass_copies',
            _has_direct_issue_outcome_owner_bypass_copy(rel, tree),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _has_direct_issue_outcome_owner_bypass_copy(rel: str, tree: ast.AST) -> bool:
    if not any(root in rel for root in _ISSUE_OUTCOME_OWNER_BYPASS_ROOTS):
        return False
    if any(rel.endswith(suffix) for suffix in _ISSUE_OUTCOME_OWNER_BYPASS_OWNER_SUFFIXES):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module != 'di_effect_tooling.cli.reporting.checks.result.issues':
            continue
        if any(alias.name == _ISSUE_CHECK_OUTCOME_IMPORT for alias in node.names):
            return True
    return False
