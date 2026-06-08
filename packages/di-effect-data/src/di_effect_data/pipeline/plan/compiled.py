"""Compiled pipeline plans.

Responsibility: Represent compiled pipeline plans with deterministic ordering metadata.
Usage: Import from plan compiler, runner, and focused tests.
Boundary: Compiled plan records only; no compilation or execution behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import TYPE_CHECKING

import attrs

from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.spec.normalization import Edge

if TYPE_CHECKING:
    from di_effect_core.runtime.maps.backend import MapBackend

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class PipelinePlan:
    """Compiled pipeline with deterministic ordering."""

    spec: PipelineSpec
    computations: 'MapBackend'
    order: tuple[str, ...]
    edges: tuple[Edge, ...]
    ir: Mapping[str, object] | None = None

    def ordered_steps(self) -> tuple[StepSpec, ...]:
        """Return ordered step specs."""
        step_map = self.spec.step_map()
        return tuple(step_map[name] for name in self.order)
