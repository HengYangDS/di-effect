"""Projection bundle helpers over a precompiled orchestration source.

Responsibility: assemble one compiled orchestration source plus many provider projections.
Usage: use when one business pipeline must project into multiple external orchestrators.
Boundary: orchestration export only; provider-specific runtime ownership stays in adapters.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_orchestration.contracts.adapters import OrchestrationAdapter
from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

# ============================================================================
# Public API
# ============================================================================


@frozen
class OrchestrationProjectionBundle:
    """One compiled orchestration source plus provider projections derived from it."""

    source: CompiledOrchestrationSource
    projections: Mapping[str, object] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Validate and normalize bundle fields."""
        if not isinstance(self.source, CompiledOrchestrationSource):
            raise TypeError('source must be a CompiledOrchestrationSource')
        object.__setattr__(
            self,
            'projections',
            {
                normalize_non_empty_str(name, field='projection name'): projection
                for name, projection in dict(self.projections or {}).items()
            },
        )

    def projection(self, name: str) -> object:
        """Return one named provider projection."""
        return self.projections[normalize_non_empty_str(name, field='name')]

    def has_projection(self, name: str) -> bool:
        """Return whether one named provider projection is present."""
        return normalize_non_empty_str(name, field='name') in self.projections


def build_projection_bundle(
    source: CompiledOrchestrationSource,
    *,
    adapters: Mapping[str, OrchestrationAdapter],
    export_formats: Optional[Mapping[str, Optional[str]]] = None,
) -> OrchestrationProjectionBundle:
    """Project one precompiled orchestration source through many adapters."""
    if not isinstance(source, CompiledOrchestrationSource):
        raise TypeError(
            'build_projection_bundle() requires a CompiledOrchestrationSource; '
            'call compile_orchestration_source() first'
        )
    formats = dict(export_formats or {})
    projections = {}
    for name, adapter in dict(adapters).items():
        normalized_name = normalize_non_empty_str(name, field='adapter name')
        projections[normalized_name] = adapter.export(
            source,
            export_format=formats.get(normalized_name),
        )
    return OrchestrationProjectionBundle(source=source, projections=projections)
