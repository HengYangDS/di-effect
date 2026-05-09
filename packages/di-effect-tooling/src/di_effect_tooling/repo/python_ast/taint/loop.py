"""Python AST loop-assignment visitor helpers.

Responsibility: provide reusable loop-aware assignment visitors over inherited taint scopes.
Usage: import from AST checks that need loop-target taint propagation.
Boundary: visitor state only; no filesystem, policy loading, or scan orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Callable
from typing import Generic
from typing import Sequence
from typing import TypeVar

from .assignment import AssignmentTrackingVisitor
from .scopes import InheritedScopes

# ============================================================================
# Types and Constants
# ============================================================================

_ScopeT = TypeVar('_ScopeT')

# ============================================================================
# Public API
# ============================================================================


class LoopAssignmentTrackingVisitor(AssignmentTrackingVisitor):
    """Assignment-tracking visitor that also taints ``for`` loop targets."""

    def visit_For(self, node: ast.For) -> None:
        """Mark loop targets from the iterable expression before traversal."""
        self._mark_targets((node.target,), node.iter)
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        """Mark async-loop targets from the iterable expression before traversal."""
        self._mark_targets((node.target,), node.iter)
        self.generic_visit(node)


class SingleScopeLoopAssignmentTrackingVisitor(LoopAssignmentTrackingVisitor, Generic[_ScopeT]):
    """Loop-assignment visitor with one inherited scope stack."""

    def __init__(
        self,
        *,
        rel_path: str,
        initial_scope: _ScopeT,
        copy_scope: Callable[[_ScopeT], _ScopeT],
    ) -> None:
        """Initialize one single-scope loop-assignment visitor."""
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
