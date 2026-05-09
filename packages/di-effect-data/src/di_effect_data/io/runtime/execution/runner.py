"""IO pipeline runner facade.

Responsibility: Provide a small runner object that delegates to IO-backed pipeline execution.
Usage: Import from tests and low-code runtime helpers.
Boundary: Delegates execution to sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import MutableMapping
from typing import Optional

from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.runtime.result import PipelineIOResult
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Public API
# ============================================================================


class PipelineIORunner:
    """Low-code IO runner for pipeline specs."""

    def __init__(self, io_manager: IOManager) -> None:
        """Initialize a pipeline IO runner."""
        self._io_manager = io_manager

    def run(
        self,
        spec: PipelineSpec,
        *,
        datasets: Optional[MutableMapping[str, object]] = None,
        registry: Optional[MetadataRegistry] = None,
        strict: bool = False,
        profile: Optional[str] = 'base',
        policy_engine: Optional[PolicyEngine] = None,
    ) -> PipelineIOResult:
        """Execute a pipeline spec with IO-backed steps."""
        return run_pipeline_with_io(
            spec,
            self._io_manager,
            datasets=datasets,
            registry=registry,
            strict=strict,
            profile=profile,
            policy_engine=policy_engine,
        )
