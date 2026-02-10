"""Orchestration adapter contract (extension-level)."""

from typing import Mapping
from typing import Optional
from typing import Tuple
from typing_extensions import Protocol

from di_effect_compat.patches import field
from di_effect_compat.patches import frozen
from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.normalize import normalize_optional_str
from di_effect_core.normalize import normalize_str_sequence

from di_effect_core.policy import PolicyEngine
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.runtime import AdapterContext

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
    'OrchestrationAdapter',
]

ADAPTER_KIND_ORCHESTRATION = 'orchestration'
CAP_EXPORT = 'export'
CAP_VALIDATE = 'validate'
CAP_POLICY_MAPPING = 'policy.mapping'
CAP_RUNTIME_CONTEXT = 'runtime.context'
CAP_ASSETS = 'assets'
CAP_EXPORT_FORMAT_DAG = 'export.format.dag'
CAP_EXPORT_FORMAT_PAYLOAD = 'export.format.payload'
CAP_EXPORT_FORMAT_DEFINITION = 'export.format.definition'


@frozen
class AdapterManifest:
    """Adapter manifest describing capabilities and export formats."""

    name: str
    adapter_type: str
    export_formats: Tuple[str, ...] = field(factory=tuple)
    capabilities: Tuple[str, ...] = field(factory=tuple)
    version: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        object.__setattr__(self, 'name', normalize_non_empty_str(self.name, field='name'))
        object.__setattr__(self, 'adapter_type', normalize_non_empty_str(self.adapter_type, field='adapter_type'))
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


class OrchestrationAdapter(Protocol):
    """Minimal adapter contract for orchestration exports."""

    def manifest(self) -> AdapterManifest:
        ...

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> list:
        ...

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[AdapterContext] = None,
    ) -> Mapping[str, object]:
        ...
