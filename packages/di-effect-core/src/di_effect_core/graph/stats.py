"""Dependency graph statistics contracts.

Responsibility: Define immutable graph statistics payloads.
Usage: Use for graph analysis output and observability formatting.
Boundary: Data contract only; no graph construction logic.
"""

# ============================================================================
# Imports
# ============================================================================

import attrs

from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class GraphStatistics:
    """Dependency graph statistics data object."""

    node_count: int
    edge_count: int
    scope_distribution: MapBackend = attrs.field(converter=map_backend)
    is_dag: bool
    avg_dependencies: float
    max_dependencies: tuple[str, str, int] | None

    def to_dict(self) -> dict:
        """Serialize statistics into a JSON-friendly mapping."""
        return {
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "scope_distribution": self.scope_distribution.to_dict(),
            "is_dag": self.is_dag,
            "avg_dependencies": self.avg_dependencies,
            "max_dependencies": {
                "id": self.max_dependencies[0],
                "name": self.max_dependencies[1],
                "count": self.max_dependencies[2],
            }
            if self.max_dependencies
            else None,
        }
