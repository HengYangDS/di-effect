"""Core data models for Pipeline Intermediate Representation (IR).

Responsibility: define the structural truth of a data pipeline.
Usage: construct in planners, consume in runners/adapters.
Boundary: immutable data structures only.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from typing import Dict
from typing import List
from typing import Optional

from di_effect_compat import attrs
from di_effect_core.serde.core import safe_encode

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PipelineIR',
    'PipelineStepIR',
]

# ============================================================================
# Models
# ============================================================================


@attrs.frozen(slots=True)
class PipelineStepIR:
    """Deterministic IR for a single pipeline execution step.

    Attributes:
        id (str): Unique identifier for the step within the pipeline.
        kind (str): The step type (e.g., 'sql', 'python', 'io').
        payload (Dict[str, object]): Step-specific execution parameters.
        dependencies (List[str]): IDs of upstream steps that must complete first.
    """

    id: str
    kind: str
    payload: Dict[str, object] = attrs.field(factory=dict)
    dependencies: List[str] = attrs.field(factory=list)


@attrs.frozen(slots=True)
class PipelineIR:
    """Root container for a deterministic pipeline IR.

    Attributes:
        name (str): Human-readable name of the pipeline.
        version (str): Schema version of the IR.
        steps (List[PipelineStepIR]): Topological sequence of steps.
        metadata (Dict[str, object]): Global pipeline metadata.
    """

    name: str
    version: str = '1.0'
    steps: List[PipelineStepIR] = attrs.field(factory=list)
    metadata: Dict[str, object] = attrs.field(factory=dict)

    def compute_cas_hash(self) -> str:
        """Compute a stable SHA-256 hash of the pipeline structure.

        Returns:
            str: The hexadecimal CAS hash.
        """
        # Use canonical JSON-safe serialization for stability
        safe_payload = safe_encode(self)
        encoded = json.dumps(safe_payload, sort_keys=True).encode('utf-8')
        return hashlib.sha256(encoded).hexdigest()


# Circular import guard for json
import json
