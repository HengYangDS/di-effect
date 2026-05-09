"""IR-first execution runner.

Responsibility: Drive pipeline execution from Core IR into one engine adapter.
Usage: Call from higher-level runners or direct IR execution flows.
Boundary: Emits audit envelopes but does not persist them.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from typing_extensions import Protocol

from di_effect_core.ir.audit import AuditEnvelope
from di_effect_core.ir.base import PipelineIR
from di_effect_data.ir.translation.builder import translate_spec_to_ir
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime.context import AdapterContext

# ============================================================================
# Protocols
# ============================================================================


class IRSupportAdapter(Protocol):
    """Protocol for adapters that support IR-first execution."""

    def execute_pipeline(
        self,
        pipeline_ir: PipelineIR,
        context: Optional[AdapterContext] = None,
    ) -> object:
        """Execute one pipeline IR payload."""


# ============================================================================
# Public API
# ============================================================================


class IRRunner:
    """Translate pipeline specs to IR and dispatch them to one adapter."""

    def __init__(self, adapter: IRSupportAdapter, origin: str = 'ir-runner') -> None:
        """Initialize the runner."""
        self._adapter = adapter
        self._origin = origin

    def run(self, spec: PipelineSpec, context: Optional[AdapterContext] = None) -> object:
        """Execute one pipeline spec through the IR-first path."""
        pipeline_ir = translate_spec_to_ir(spec)
        cas_hash = pipeline_ir.compute_cas_hash()

        # Construct the audit envelope to keep the IR execution contract explicit.
        _ = AuditEnvelope(
            cas_hash=cas_hash,
            governance_stage='execute',
            origin=self._origin,
            metadata={'pipeline_name': spec.name},
        )

        return self._adapter.execute_pipeline(pipeline_ir, context=context)
