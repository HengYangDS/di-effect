"""Graph data models.

Responsibility: Define graph statistics and edge models so behavior stays consistent.
Usage: Used by DependencyGraph for analysis output.
Boundary: No graph construction logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat import attrs
from di_effect_core.keys.core import DepKey

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'GraphStatistics',
    'DependencyEdge',
]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class GraphStatistics:
    """Dependency graph statistics data object."""

    node_count: int
    edge_count: int
    scope_distribution: Dict[str, int]
    is_dag: bool
    avg_dependencies: float
    max_dependencies: Optional[Tuple[str, str, int]]

    def to_dict(self) -> dict:
        """Serialize statistics into a JSON-friendly mapping.

        Returns:
            Dictionary with summary statistics and max dependency info.
        """
        return {
            'node_count': self.node_count,
            'edge_count': self.edge_count,
            'scope_distribution': self.scope_distribution,
            'is_dag': self.is_dag,
            'avg_dependencies': self.avg_dependencies,
            'max_dependencies': {
                'id': self.max_dependencies[0],
                'name': self.max_dependencies[1],
                'count': self.max_dependencies[2],
            }
            if self.max_dependencies
            else None,
        }


@attrs.frozen
class DependencyEdge:
    """Directed edge between dependency keys."""

    dependency: DepKey
    lazy: bool = False
