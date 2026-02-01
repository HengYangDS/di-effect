"""Orchestration adapter contract (extension-level)."""

from typing import Mapping
from typing import Optional
from typing_extensions import Protocol

from di_effect_core.policy import PolicyEngine
from di_effect_data.pipeline import PipelineSpec
from di_effect_data.runtime import AdapterContext

__all__ = [
    'OrchestrationAdapter',
]


class OrchestrationAdapter(Protocol):
    """Minimal adapter contract for orchestration exports."""

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = False,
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
