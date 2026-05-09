"""Python AST inherited-scope helpers.

Responsibility: manage copied inherited scope stacks for AST visitors.
Usage: import from taint visitors that need reusable scope push/pop behavior.
Boundary: in-memory visitor state only; no AST diagnostics or repository access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Generic
from typing import List
from typing import Optional
from typing import TypeVar

# ============================================================================
# Types and Constants
# ============================================================================

_ScopeT = TypeVar('_ScopeT')

# ============================================================================
# Public API
# ============================================================================


class InheritedScopes(Generic[_ScopeT]):
    """Track inherited visitor scopes that copy parent state on push."""

    def __init__(
        self,
        initial: _ScopeT,
        *,
        copy_scope: Callable[[_ScopeT], _ScopeT],
    ) -> None:
        """Initialize the scope stack with one copied root frame."""
        self._copy_scope = copy_scope
        self._scopes: List[_ScopeT] = [copy_scope(initial)]

    @property
    def current(self) -> _ScopeT:
        """Return the current scope state."""
        return self._scopes[-1]

    def push(self, *, mutate: Optional[Callable[[_ScopeT], None]] = None) -> None:
        """Push a copied scope and optionally mutate the new top frame."""
        scope = self._copy_scope(self.current)
        if mutate is not None:
            mutate(scope)
        self._scopes.append(scope)

    def pop(self) -> None:
        """Pop the current scope frame."""
        self._scopes.pop()
