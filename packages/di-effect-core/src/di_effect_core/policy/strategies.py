"""Strategy registry utilities for policy evaluation.

Responsibility: Policy strategy registration and lookup helpers.
Usage: Use to select policy behaviors by name or key.
Boundary: No concrete policy implementations.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Generic
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Optional
from typing import TypeVar

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'StrategyEntry',
    'StrategyRegistry',
]

# ============================================================================
# Types and Constants
# ============================================================================

S = TypeVar('S')

# ============================================================================
# Public API
# ============================================================================


@frozen
class StrategyEntry(Generic[S]):
    """Immutable registry entry with priority and insertion order.

    Attributes:
        strategy (S): Stored strategy.
        priority (int): Stored priority.
        order (int): Stored order.
    """

    strategy: S
    priority: int
    order: int


class StrategyRegistry(Generic[S]):
    """Priority-ordered strategy registry with stable iteration order."""

    __slots__ = ('_counter', '_dirty', '_entries', '_ordered')

    def __init__(self, strategies: Optional[Iterable[S]] = None) -> None:
        """Initialize the registry.

        Args:
            strategies (Optional[Iterable[S]]): Optional initial strategies to register.
        """
        self._entries: List[StrategyEntry[S]] = []
        self._ordered: List[S] = []
        self._dirty = False
        self._counter = 0
        if strategies:
            for strategy in strategies:
                self.register(strategy)

    def register(self, strategy: S, *, priority: int = 0) -> None:
        """Register a strategy with optional priority.

        Args:
            strategy (S): Strategy instance to register.
            priority (int): Priority for ordering (higher runs first).
        """
        self._entries.append(
            StrategyEntry(strategy=strategy, priority=priority, order=self._counter)
        )
        self._counter += 1
        self._dirty = True

    def unregister(self, strategy: S) -> None:
        """Remove a strategy by identity.

        Args:
            strategy (S): Strategy instance to remove.
        """
        self._entries = [entry for entry in self._entries if entry.strategy is not strategy]
        self._dirty = True

    def clear(self) -> None:
        """Remove all strategies.

        Notes:
            Resets ordering and priority state.
        """
        self._entries = []
        self._ordered = []
        self._dirty = False
        self._counter = 0

    def reset(self, strategies: Iterable[S] = ()) -> None:
        """Reset registry to the provided strategies.

        Args:
            strategies (Iterable[S]): Iterable of strategies to register.
        """
        self.clear()
        for strategy in reversed(list(strategies)):
            self.register(strategy)

    def snapshot(self) -> List[S]:
        """Return a stable snapshot of strategies in execution order.

        Returns:
            List[S]: Computed result.
        """
        return list(self._get_ordered())

    def __iter__(self) -> Iterator[S]:
        """Iterate over strategies in execution order.

        Returns:
            Iterator[S]: Computed result.
        """
        return iter(self._get_ordered())

    def __len__(self) -> int:
        """Return the number of registered strategies.

        Returns:
            int: Computed result.
        """
        return len(self._entries)

    def _get_ordered(self) -> List[S]:
        """Return ordered.

        Returns:
            List[S]: Computed result.
        """
        if self._dirty:
            self._ordered = [
                entry.strategy
                for entry in sorted(
                    self._entries,
                    key=lambda item: (item.priority, item.order),
                    reverse=True,
                )
            ]
            self._dirty = False
        return self._ordered
