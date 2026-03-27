"""Observability payload formatting.

Responsibility: Shape observability payloads for logs and metrics.
Usage: Use before emitting telemetry payloads.
Boundary: Does not emit telemetry.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any

from di_effect_core.graph.models import GraphStatistics
from di_effect_core.injector.config import ResolutionMetrics
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TextFormatter',
    'JSONFormatter',
]

# ============================================================================
# Public API
# ============================================================================


class TextFormatter:
    """Plain text formatter for diagnostics."""

    def format_statistics(self, stats: GraphStatistics) -> str:
        """Format graph statistics as text.

        Args:
            stats (GraphStatistics): Graph statistics to format.

        Returns:
            str: Human-readable statistics string.
        """
        max_dep = (
            f'{stats.max_dependencies[1]} ({stats.max_dependencies[2]})'
            if stats.max_dependencies
            else 'None'
        )
        return (
            'Dependency Graph Statistics:\n'
            f'  Nodes: {stats.node_count}\n'
            f'  Edges: {stats.edge_count}\n'
            f'  Scopes: {stats.scope_distribution}\n'
            f'  Is DAG: {stats.is_dag}\n'
            f'  Avg Dependencies: {stats.avg_dependencies:.2f}\n'
            f'  Max Dependencies: {max_dep}'
        )

    def format_metrics(self, metrics: ResolutionMetrics) -> str:
        """Format resolution metrics as text.

        Args:
            metrics (ResolutionMetrics): Resolution metrics to format.

        Returns:
            str: Human-readable metrics string.
        """
        data = metrics.to_dict()
        return (
            'Resolution Performance:\n'
            '  Time: {time:.2f}ms\n'
            '  Cache Hit Rate: {hit_rate:.1%}\n'
            '  Dependencies: {deps}'
        ).format(
            time=metrics.resolution_time_ms,
            hit_rate=data['cache_hit_rate'],
            deps=metrics.dependencies_resolved,
        )


class JSONFormatter:
    """JSON formatter for structured logs."""

    def format(self, data_obj: Any) -> str:
        """Format a serializable object to JSON.

        Args:
            data_obj (Any): Object with a ``to_dict`` method.

        Returns:
            str: JSON string.
        """
        return json.dumps(safe_encode(data_obj.to_dict()), indent=2)
