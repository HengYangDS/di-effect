"""IR-first execution runner.

Responsibility: drive pipeline execution using Core IR and Engine Adapters.
Usage: call from higher-level runners or direct IR execution flows.
Boundary: IR-driven execution only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

from typing_extensions import Protocol

from di_effect_core.ir.audit import AuditEnvelope
from di_effect_core.ir.base import PipelineIR
from di_effect_data.ir.builder import translate_spec_to_ir
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime import AdapterContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'IRRunner',
    'IRSupportAdapter',
]

# ============================================================================
# Protocols
# ============================================================================


class IRSupportAdapter(Protocol):
    """Protocol for adapters that support IR-first execution."""

    def execute_pipeline(
        self, pipeline_ir: PipelineIR, context: Optional[AdapterContext] = None
    ) -> Any:
        """Execute one pipeline IR on the target engine.

        Args:
            pipeline_ir (PipelineIR): Pipeline IR to execute.
            context (Optional[AdapterContext]): Optional adapter context.

        Returns:
            Any: Execution result.
        """
        ...


# ============================================================================
# Public API
# ============================================================================


class IRRunner:
    """Runner that translates specs to IR and dispatches to adapters."""

    def __init__(self, adapter: IRSupportAdapter, origin: str = 'ir-runner') -> None:
        """Initialize the IR runner.

        Args:
            adapter (IRSupportAdapter): Engine adapter.
            origin (str): Identity of the runner.
        """
        self._adapter = adapter
        self._origin = origin

    def run(self, spec: PipelineSpec, context: Optional[AdapterContext] = None) -> Any:
        """Execute a pipeline spec using the IR-first path.

        Args:
            spec (PipelineSpec): Pipeline specification.
            context (Optional[AdapterContext]): Runtime context.

        Returns:
            Any: Execution result from the adapter.
        """
        # 1. Translate to Core IR
        pipeline_ir = translate_spec_to_ir(spec)
        cas_hash = pipeline_ir.compute_cas_hash()

        # 2. Emit Audit Envelope (In a real implementation, this would log/store)
        _audit = AuditEnvelope(
            cas_hash=cas_hash,
            governance_stage='execute',
            origin=self._origin,
            metadata={'pipeline_name': spec.name},
        )

        # 3. Dispatch to Adapter
        return self._adapter.execute_pipeline(pipeline_ir, context=context)
