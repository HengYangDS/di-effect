"""Python AST inherited-scope helpers.

Responsibility: manage copied inherited scope stacks for AST visitors.
Usage: import from taint visitors that need reusable scope push/pop behavior.
Boundary: in-memory visitor state only; no AST diagnostics or repository access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import TypeVar

# ============================================================================
# Types and Constants
# ============================================================================

_ScopeT = TypeVar('_ScopeT')

# ============================================================================
# Public API
# ============================================================================


class InheritedScopes[ScopeT]:
    """Track inherited visitor scopes that copy parent state on push."""

    def __init__(
        self,
        initial: ScopeT,
        *,
        copy_scope: Callable[[ScopeT], ScopeT],
    ) -> None:
        """Initialize the scope stack with one copied root frame."""
        self._copy_scope = copy_scope
        self._scopes: list[ScopeT] = [copy_scope(initial)]

    @property
    def current(self) -> ScopeT:
        """Return the current scope state."""
        return self._scopes[-1]

    def push(self, *, mutate: Callable[[ScopeT], None] | None = None) -> None:
        """Push a copied scope and optionally mutate the new top frame."""
        scope = self._copy_scope(self.current)
        if mutate is not None:
            mutate(scope)
        self._scopes.append(scope)

    def pop(self) -> None:
        """Pop the current scope frame."""
        self._scopes.pop()
