"""Directed graph kernel model helpers.

Responsibility: define reusable graph node and edge value objects for the shared kernel.
Usage: import from kernel implementations and graph adapters that need stable graph contracts.
Boundary: data contracts only; no traversal, normalization, or cycle logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

import di_effect_foundation.runtime.attrs as attrs
from di_effect_foundation.runtime.map_backend import MapBackend
from di_effect_foundation.runtime.map_backend import map_backend

# ============================================================================
# Definition Support
# ============================================================================


def _as_map_backend(value: Mapping[str, object] | None) -> 'MapBackend':
    if value is None:
        return map_backend()
    return map_backend(dict(value))


# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class GraphNode:
    """One typed node in the graph kernel."""

    node_id: str
    kind: str
    attributes: 'MapBackend' = attrs.field(
        factory=map_backend,
        converter=lambda value: _as_map_backend(value),  # noqa: PLW0108
    )

    def to_mapping(self) -> dict[str, object]:
        """Return one JSON-friendly node mapping."""
        payload: dict[str, object] = {'id': self.node_id, 'kind': self.kind}
        payload.update(dict(self.attributes.items()))
        return payload


@attrs.frozen
class GraphEdge:
    """One typed directed edge in the graph kernel."""

    source: str
    relation_type: str
    target: str
    attributes: 'MapBackend' = attrs.field(
        factory=map_backend,
        converter=lambda value: _as_map_backend(value),  # noqa: PLW0108
    )

    def to_mapping(self) -> dict[str, object]:
        """Return one JSON-friendly relationship mapping."""
        payload: dict[str, object] = {
            'from': self.source,
            'type': self.relation_type,
            'to': self.target,
        }
        payload.update(dict(self.attributes.items()))
        return payload
