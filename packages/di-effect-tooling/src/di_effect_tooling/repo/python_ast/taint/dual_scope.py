"""Python AST dual-scope assignment visitor helpers.

Responsibility: provide reusable assignment visitors that track paired inherited taint scopes.
Usage: import from AST checks that need independent primary and secondary taint scopes.
Boundary: visitor state only; no filesystem, policy loading, or scan orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import Callable
from typing import Generic
from typing import Optional
from typing import Sequence
from typing import TypeVar

from .assignment import AssignmentTrackingVisitor
from .scopes import InheritedScopes

# ============================================================================
# Types and Constants
# ============================================================================

_ScopeT = TypeVar('_ScopeT')
_AuxScopeT = TypeVar('_AuxScopeT')

# ============================================================================
# Public API
# ============================================================================


class DualScopeAssignmentTrackingVisitor(
    AssignmentTrackingVisitor,
    Generic[_ScopeT, _AuxScopeT],
):
    """Assignment-tracking visitor with two inherited scope stacks."""

    def __init__(
        self,
        *,
        rel_path: str,
        primary_initial_scope: _ScopeT,
        primary_copy_scope: Callable[[_ScopeT], _ScopeT],
        secondary_initial_scope: _AuxScopeT,
        secondary_copy_scope: Callable[[_AuxScopeT], _AuxScopeT],
    ) -> None:
        """Initialize one dual-scope assignment-tracking visitor."""
        super().__init__(rel_path=rel_path)
        self._primary_scopes: InheritedScopes[_ScopeT] = InheritedScopes(
            primary_initial_scope,
            copy_scope=primary_copy_scope,
        )
        self._secondary_scopes: InheritedScopes[_AuxScopeT] = InheritedScopes(
            secondary_initial_scope,
            copy_scope=secondary_copy_scope,
        )

    @property
    def current_primary_scope(self) -> _ScopeT:
        """Return the current primary inherited scope value."""
        return self._primary_scopes.current

    @property
    def current_secondary_scope(self) -> _AuxScopeT:
        """Return the current secondary inherited scope value."""
        return self._secondary_scopes.current

    def _scope_stacks(self) -> Sequence[InheritedScopes]:
        """Return the inherited scope stacks managed by this visitor."""
        return (self._primary_scopes, self._secondary_scopes)

    def _visit_with_pushed_scopes(
        self,
        node: ast.AST,
        *,
        primary_mutate: Optional[Callable[[_ScopeT], None]] = None,
        secondary_mutate: Optional[Callable[[_AuxScopeT], None]] = None,
    ) -> None:
        """Visit one node after pushing both tracked scopes with optional mutations."""
        self._primary_scopes.push(mutate=primary_mutate)
        self._secondary_scopes.push(mutate=secondary_mutate)
        self.generic_visit(node)
        self._secondary_scopes.pop()
        self._primary_scopes.pop()
