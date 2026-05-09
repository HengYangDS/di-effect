"""Compiled pipeline plans.

Responsibility: Represent compiled pipeline plans with deterministic ordering metadata.
Usage: Import from plan compiler, runner, and focused tests.
Boundary: Compiled plan records only; no compilation or execution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_core.computation.core import Computation
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.spec.normalization import Edge

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class PipelinePlan:
    """Compiled pipeline with deterministic ordering."""

    spec: PipelineSpec
    computations: MapBackend[str, Computation]
    order: Tuple[str, ...]
    edges: Tuple[Edge, ...]
    ir: Optional[Mapping[str, object]] = None

    def ordered_steps(self) -> Tuple[StepSpec, ...]:
        """Return ordered step specs."""
        step_map = self.spec.step_map()
        return tuple(step_map[name] for name in self.order)
