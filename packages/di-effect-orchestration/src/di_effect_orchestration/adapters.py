"""Orchestration adapter contract (extension-level).

Responsibility: Define orchestration adapter contract (extension-level).
Usage: Use to bridge external systems into di-effect.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from typing_extensions import Protocol

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_core.ir.base import PipelineIR
from di_effect_core.ir.query import QueryPlanIR
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.runtime import AdapterContext

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AdapterManifest',
    'ADAPTER_KIND_ORCHESTRATION',
    'CAP_ASSETS',
    'CAP_EXPORT',
    'CAP_EXPORT_FORMAT_DAG',
    'CAP_EXPORT_FORMAT_DEFINITION',
    'CAP_EXPORT_FORMAT_PAYLOAD',
    'CAP_POLICY_MAPPING',
    'CAP_RUNTIME_CONTEXT',
    'CAP_VALIDATE',
    'EngineAdapter',
    'OrchestrationAdapter',
]

# ============================================================================
# Types and Constants
# ============================================================================

ADAPTER_KIND_ORCHESTRATION = 'orchestration'
CAP_EXPORT = 'export'
CAP_VALIDATE = 'validate'
CAP_POLICY_MAPPING = 'policy.mapping'
CAP_RUNTIME_CONTEXT = 'runtime.context'
CAP_ASSETS = 'assets'
CAP_EXPORT_FORMAT_DAG = 'export.format.dag'
CAP_EXPORT_FORMAT_PAYLOAD = 'export.format.payload'
CAP_EXPORT_FORMAT_DEFINITION = 'export.format.definition'

# ============================================================================
# Protocols
# ============================================================================


class EngineAdapter(Protocol):
    """Execution engine adapter contract for IR-first computing."""

    def manifest(self) -> 'AdapterManifest':  # pragma: no cover
        """Return engine manifest metadata.

        Returns:
            AdapterManifest: Engine manifest.
        """
        ...

    def execute_pipeline(
        self,
        pipeline_ir: PipelineIR,
        context: Optional[AdapterContext] = None,
    ) -> object:  # pragma: no cover
        """Execute one data pipeline IR end-to-end.

        Args:
            pipeline_ir (PipelineIR): Pipeline Intermediate Representation.
            context (Optional[AdapterContext]): Optional runtime context.

        Returns:
            object: Engine-specific execution summary.
        """
        ...

    def execute_query(
        self,
        query_plan: QueryPlanIR,
        context: Optional[AdapterContext] = None,
    ) -> object:  # pragma: no cover
        """Execute one relational query plan.

        Args:
            query_plan (QueryPlanIR): Logical Query IR.
            context (Optional[AdapterContext]): Optional runtime context.

        Returns:
            object: Engine-specific query result (e.g. DataFrame or Cursor).
        """
        ...


class OrchestrationAdapter(Protocol):
    """Minimal adapter contract for orchestration exports."""

    def manifest(self) -> 'AdapterManifest':  # pragma: no cover
        """Return adapter manifest metadata.

        Returns:
            AdapterManifest: Adapter manifest metadata.
        """
        ...

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:  # pragma: no cover
        """Validate a pipeline spec for export.

        Args:
            spec (PipelineSpec): Pipeline specification.
            strict (bool): Whether to treat warnings as errors.
            profile (Optional[str]): Optional metadata profile name.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            list: Validation issues.
        """
        ...

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[AdapterContext] = None,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        export_format: Optional[str] = None,
        policy_engine: Optional[PolicyEngine] = None,
    ) -> object:  # pragma: no cover
        """Export a pipeline spec into orchestration artifacts.

        Args:
            spec (PipelineSpec): Pipeline specification.
            context (Optional[AdapterContext]): Optional adapter context.
            strict (bool): Whether to treat warnings as errors.
            profile (Optional[str]): Optional metadata profile name.
            export_format (Optional[str]): Export format override.
            policy_engine (Optional[PolicyEngine]): Optional policy engine override.

        Returns:
            object: Adapter-specific export artifact.
        """
        ...


# ============================================================================
# Public API
# ============================================================================


@frozen
class AdapterManifest:
    """Adapter manifest describing capabilities and export formats.

    Attributes:
        name (str): Adapter name.
        adapter_type (str): Adapter type identifier.
        export_formats (Tuple[str, ...]): Supported export format names.
        capabilities (Tuple[str, ...]): Supported capability identifiers.
        version (Optional[str]): Optional adapter version string.
    """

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
