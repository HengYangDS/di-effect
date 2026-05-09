"""Orchestration adapter contract (extension-level).

Responsibility: Define orchestration adapter contract (extension-level).
Usage: Use to bridge external systems into di-effect.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING
from typing import Optional
from typing import Tuple

from typing_extensions import Protocol

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.ir.base import PipelineIR
from di_effect_core.ir.query import QueryPlanIR
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_data.runtime.context import AdapterContext

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_orchestration.runtime.compiled.source import CompiledOrchestrationSource

# ============================================================================
# Types and Constants
# ============================================================================

ADAPTER_KIND_ORCHESTRATION = 'orchestration'
CAP_EXPORT = 'export'
CAP_POLICY_MAPPING = 'policy.mapping'
CAP_RUNTIME_CONTEXT = 'runtime.context'
CAP_ASSETS = 'assets'
CAP_EXPORT_FORMAT_DAG = 'export.format.dag'
CAP_EXPORT_FORMAT_PAYLOAD = 'export.format.payload'
CAP_EXPORT_FORMAT_DEFINITION = 'export.format.definition'

# ============================================================================
# Protocols
# ============================================================================


class OrchestrationAdapter(Protocol):
    """Minimal adapter contract for orchestration exports.

    Implementations export only precompiled orchestration sources produced by
    ``di_effect_orchestration.runtime.compilation.compile_orchestration_source()``.
    """

    def manifest(self) -> 'AdapterManifest':  # pragma: no cover
        """Return adapter manifest metadata."""
        ...

    def export(
        self,
        source: 'CompiledOrchestrationSource',
        *,
        export_format: Optional[str] = None,
    ) -> object:  # pragma: no cover
        """Project a compiled orchestration source into provider artifacts."""
        ...


# ============================================================================
# Public API
# ============================================================================


@frozen
class AdapterManifest:
    """Adapter manifest describing capabilities and export formats."""

    name: str
    adapter_type: str
    export_formats: Tuple[str, ...] = field(factory=tuple)
    capabilities: Tuple[str, ...] = field(factory=tuple)
    version: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize manifest fields."""
        object.__setattr__(self, 'name', normalize_non_empty_str(self.name, field='name'))
        object.__setattr__(
            self, 'adapter_type', normalize_non_empty_str(self.adapter_type, field='adapter_type')
        )
        object.__setattr__(
            self,
            'export_formats',
            normalize_str_sequence(self.export_formats or (), field='export_formats'),
        )
        object.__setattr__(
            self,
            'capabilities',
            normalize_str_sequence(self.capabilities or (), field='capabilities'),
        )
        object.__setattr__(
            self,
            'version',
            normalize_optional_str(self.version, field='version'),
        )


# ============================================================================
# Private Helpers
# ============================================================================


class _EngineAdapter(Protocol):
    """Execution engine adapter contract for IR-first computing."""

    def manifest(self) -> 'AdapterManifest':  # pragma: no cover
        """Return engine manifest metadata."""
        ...

    def execute_pipeline(
        self,
        pipeline_ir: PipelineIR,
        context: Optional[AdapterContext] = None,
    ) -> object:  # pragma: no cover
        """Execute one data pipeline IR end-to-end."""
        ...

    def execute_query(
        self,
        query_plan: QueryPlanIR,
        context: Optional[AdapterContext] = None,
    ) -> object:  # pragma: no cover
        """Execute one relational query plan."""
        ...
