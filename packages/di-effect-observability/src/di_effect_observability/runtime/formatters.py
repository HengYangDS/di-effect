"""Observability payload formatting.

Responsibility: Shape observability payloads for logs and metrics.
Usage: Use before emitting telemetry payloads.
Boundary: Does not emit telemetry.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.graph.stats import GraphStatistics
from di_effect_core.injector.resolution_metrics import ResolutionMetrics
from di_effect_core.serde.core import safe_encode

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Public API
# ============================================================================


class TextFormatter:
    """Plain text formatter for diagnostics."""

    def format_statistics(self, stats: GraphStatistics) -> str:
        """Format graph statistics as text."""
        max_dep = (
            f"{stats.max_dependencies[1]} ({stats.max_dependencies[2]})"
            if stats.max_dependencies
            else "None"
        )
        scopes = dict(sorted(stats.scope_distribution.items()))
        return (
            "Dependency Graph Statistics:\n"
            f"  Nodes: {stats.node_count}\n"
            f"  Edges: {stats.edge_count}\n"
            f"  Scopes: {scopes}\n"
            f"  Is DAG: {stats.is_dag}\n"
            f"  Avg Dependencies: {stats.avg_dependencies:.2f}\n"
            f"  Max Dependencies: {max_dep}"
        )

    def format_metrics(self, metrics: ResolutionMetrics) -> str:
        """Format resolution metrics as text."""
        data = metrics.to_dict()
        return (
            "Resolution Performance:\n"
            "  Time: {time:.2f}ms\n"
            "  Cache Hit Rate: {hit_rate:.1%}\n"
            "  Dependencies: {deps}"
        ).format(
            time=metrics.resolution_time_ms,
            hit_rate=data["cache_hit_rate"],
            deps=metrics.dependencies_resolved,
        )


class JSONFormatter:
    """JSON formatter for structured logs."""

    def format(self, data_obj: object) -> str:
        """Format a serializable object to JSON."""
        to_dict = getattr(data_obj, "to_dict", None)
        payload = cast("Callable[[], object]", to_dict)() if callable(to_dict) else data_obj
        return json.dumps(safe_encode(payload), indent=2)
