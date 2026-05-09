"""Core data models for Pipeline Intermediate Representation (IR).

Responsibility: define the structural truth of a data pipeline.
Usage: construct in planners, consume in runners/adapters.
Boundary: immutable data structures only.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Dict
from typing import List

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class PipelineStepIR:
    """Deterministic IR for a single pipeline execution step."""

    id: str
    kind: str
    payload: Dict[str, object] = attrs.field(factory=dict)
    dependencies: List[str] = attrs.field(factory=list)


@attrs.frozen(slots=True)
class PipelineIR:
    """Root container for a deterministic pipeline IR."""

    name: str
    version: str = '1.0'
    steps: List[PipelineStepIR] = attrs.field(factory=list)
    metadata: Dict[str, object] = attrs.field(factory=dict)

    def compute_cas_hash(self) -> str:
        """Compute a stable SHA-256 hash of the pipeline structure."""
        # Use canonical JSON-safe serialization for stability
        safe_payload = safe_encode(self)
        encoded = json.dumps(safe_payload, sort_keys=True)
        return digest_text(encoded)
