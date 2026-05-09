"""Python AST assignment-tracking visitor helpers.

Responsibility: provide reusable assignment-tracking visitors over inherited taint scopes.
Usage: import from AST checks that need single-scope assignment taint tracking.
Boundary: visitor state only; no filesystem, policy loading, or scan orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Callable
from typing import Generic
from typing import Iterable
from typing import Sequence
from typing import TypeVar

from .issues import IssueCollectingVisitor
from .scopes import InheritedScopes

# ============================================================================
# Types and Constants
# ============================================================================

_ScopeT = TypeVar('_ScopeT')

# ============================================================================
# Definition Support
# ============================================================================


class _ScopedIssueVisitor(IssueCollectingVisitor):
    """Base visitor that pushes inherited scopes for nested function/class bodies."""

    def _scope_stacks(self) -> Sequence[InheritedScopes]:
        """Return the inherited scope stacks managed by this visitor."""
        return ()

    def _push_scopes(self) -> None:
        """Push all inherited scopes in declaration order."""
        for scope in self._scope_stacks():
            scope.push()

    def _pop_scopes(self) -> None:
        """Pop all inherited scopes in reverse declaration order."""
        for scope in reversed(self._scope_stacks()):
            scope.pop()

    def _visit_with_new_scope(self, node: ast.AST) -> None:
        """Visit one nested scope with inherited visitor state."""
        self._push_scopes()
        self.generic_visit(node)
        self._pop_scopes()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Visit one nested function body with inherited scope state."""
        self._visit_with_new_scope(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Visit one nested async function body with inherited scope state."""
        self._visit_with_new_scope(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Visit one nested class body with inherited scope state."""
        self._visit_with_new_scope(node)


# ============================================================================
# Public API
# ============================================================================


class AssignmentTrackingVisitor(_ScopedIssueVisitor):
    """Base visitor that taints assignment targets before walking child nodes."""

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark targets from one value expression."""
        raise NotImplementedError

    def visit_Assign(self, node: ast.Assign) -> None:
        """Mark assignment targets before traversing child nodes."""
        self._mark_targets(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        """Mark annotated assignment targets before traversing child nodes."""
        if node.value is not None:
            self._mark_targets((node.target,), node.value)
        self.generic_visit(node)


class SingleScopeAssignmentTrackingVisitor(AssignmentTrackingVisitor, Generic[_ScopeT]):
    """Assignment-tracking visitor with one inherited scope stack."""

    def __init__(
        self,
        *,
        rel_path: str,
        initial_scope: _ScopeT,
        copy_scope: Callable[[_ScopeT], _ScopeT],
    ) -> None:
        """Initialize one single-scope assignment-tracking visitor."""
        super().__init__(rel_path=rel_path)
        self._tracked_scopes: InheritedScopes[_ScopeT] = InheritedScopes(
            initial_scope,
            copy_scope=copy_scope,
        )

    @property
    def current_scope(self) -> _ScopeT:
        """Return the current inherited scope value."""
        return self._tracked_scopes.current

    def _scope_stacks(self) -> Sequence[InheritedScopes]:
        """Return the inherited scope stacks managed by this visitor."""
        return (self._tracked_scopes,)
