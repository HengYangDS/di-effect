"""IO pipeline runner facade.

Responsibility: Provide a small runner object that delegates to IO-backed pipeline execution.
Usage: Import from tests and low-code runtime helpers.
Boundary: Delegates execution to sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import MutableMapping

from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.runtime.result import PipelineIOResult
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PipelineIORunner:
    """Low-code IO runner for pipeline specs."""

    _io_manager: IOManager

    def run(
        self,
        spec: PipelineSpec,
        *,
        datasets: MutableMapping[str, object] | None = None,
        registry: MetadataRegistry | None = None,
        strict: bool = False,
        profile: str | None = 'base',
        policy_engine: PolicyEngine | None = None,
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
