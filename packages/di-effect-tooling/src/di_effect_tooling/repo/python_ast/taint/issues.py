"""Python AST issue-collecting visitor helpers.

Responsibility: provide reusable AST visitors that collect normalized issue strings.
Usage: import from taint and policy visitors that record AST issues.
Boundary: visitor bookkeeping only; no filesystem, policy loading, or scanner orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

# ============================================================================
# Public API
# ============================================================================


class IssueCollectingVisitor(ast.NodeVisitor):
    """Base visitor that accumulates normalized ``path:line: issue`` strings."""

    def __init__(self, *, rel_path: str) -> None:
        """Initialize the visitor with one normalized repo-relative path label."""
        self._rel_path = rel_path
        self._issues: List[str] = []

    @property
    def issues(self) -> List[str]:
        """Return collected issues."""
        return list(self._issues)

    def _record_issue(self, *, lineno: int, issue_label: str) -> None:
        """Append one normalized issue entry."""
        self._issues.append(f'{self._rel_path}:{lineno}: {issue_label}')
