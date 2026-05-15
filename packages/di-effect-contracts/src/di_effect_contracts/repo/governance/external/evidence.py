"""External governance evidence-sink contracts.

Responsibility: model external evidence sinks for governance transitions.
Usage: import from external governance composition before projecting to transition profiles.
Boundary: evidence-sink normalization only; no evidence writing, Chronicle persistence, or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class EvidenceSink:
    """External project evidence sink contract."""

    sink_id: str = ''
    kind: str = 'local'
    refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize evidence sink identity."""
        sink_id = normalize_transition_runtime_text(self.sink_id) or 'evidence.local'
        object.__setattr__(self, 'sink_id', sink_id)
        object.__setattr__(self, 'kind', normalize_transition_runtime_text(self.kind) or 'local')


def build_evidence_sink(
    *,
    sink_id: str = '',
    kind: str = 'local',
    refs: object = None,
    metadata: Optional[Mapping[str, object]] = None,
) -> EvidenceSink:
    """Build one external evidence sink."""
    return EvidenceSink(
        sink_id=sink_id,
        kind=kind,
        refs=refs or (),
        metadata=metadata or {},
    )
