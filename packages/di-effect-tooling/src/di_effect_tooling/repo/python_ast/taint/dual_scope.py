"""Python AST dual-scope assignment visitor helpers.

Responsibility: provide reusable assignment visitors that track paired inherited taint scopes.
Usage: import from AST checks that need independent primary and secondary taint scopes.
Boundary: visitor state only; no filesystem, policy loading, or scan orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Callable
from collections.abc import Sequence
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


class DualScopeAssignmentTrackingVisitor[ScopeT, AuxScopeT](
    AssignmentTrackingVisitor,
):
    """Assignment-tracking visitor with two inherited scope stacks."""

    def __init__(
        self,
        *,
        rel_path: str,
        primary_initial_scope: ScopeT,
        primary_copy_scope: Callable[[ScopeT], ScopeT],
        secondary_initial_scope: AuxScopeT,
        secondary_copy_scope: Callable[[AuxScopeT], AuxScopeT],
    ) -> None:
        """Initialize one dual-scope assignment-tracking visitor."""
        super().__init__(rel_path=rel_path)
        self._primary_scopes: InheritedScopes[ScopeT] = InheritedScopes(
            primary_initial_scope,
            copy_scope=primary_copy_scope,
        )
        self._secondary_scopes: InheritedScopes[AuxScopeT] = InheritedScopes(
            secondary_initial_scope,
            copy_scope=secondary_copy_scope,
        )

    @property
    def current_primary_scope(self) -> ScopeT:
        """Return the current primary inherited scope value."""
        return self._primary_scopes.current

    @property
    def current_secondary_scope(self) -> AuxScopeT:
        """Return the current secondary inherited scope value."""
        return self._secondary_scopes.current

    def _scope_stacks(self) -> Sequence[InheritedScopes]:
        return (self._primary_scopes, self._secondary_scopes)

    def _visit_with_pushed_scopes(
        self,
        node: ast.AST,
        *,
        primary_mutate: Callable[[ScopeT], None] | None = None,
        secondary_mutate: Callable[[AuxScopeT], None] | None = None,
    ) -> None:
        self._primary_scopes.push(mutate=primary_mutate)
        self._secondary_scopes.push(mutate=secondary_mutate)
        self.generic_visit(node)
        self._secondary_scopes.pop()
        self._primary_scopes.pop()
