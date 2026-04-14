"""Tools Layer: Data Pipeline Specification.

Architecture Layer: Tools (Composition Utilities)
Tool: PipelineSpec DSL for declarative data pipelines
Reference: ADR-023 (Spec/Plan/Runner separation)

Run: python -m examples.dsl_and_pipelines.pipeline
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

import di_effect_data.runtime as runtime_module
from di_effect_data.metadata_registry.constants import LEVEL_WARNING
from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step

# ============================================================================
# Public API
# ============================================================================


@step(
    outputs=('daily_bars',),
    metadata={
        'source.type': 'file',
        'source.path': '/data/a_share/daily_bars.parquet',
        'source.format': 'parquet',
    },
)
def extract() -> int:
    """Extract a sample dataset from a file source."""
    return 1


@step(
    inputs=('daily_bars',),
    outputs=('daily_factors',),
    metadata={
        'quality.checks': ['row_count', 'schema'],
        'cache.enabled': True,
    },
)
def transform(value: int) -> int:
    """Transform the extracted value into a derived metric."""
    return value + 1


class DummyAdapter:
    """Example adapter implementing the orchestration contract."""

    def validate(
        self,
        spec: PipelineSpec,
        *,
        strict: bool = True,
        profile: Optional[str] = 'base',
    ) -> list:
        """Validate the pipeline spec against the metadata registry.

        Returns:
            list: Validation issues reported by the spec validator.
        """
        return spec.validate(
            registry=DEFAULT_METADATA_REGISTRY,
            strict=strict,
            profile=profile,
        )

    def export(
        self,
        spec: PipelineSpec,
        context: Optional[runtime_module.AdapterContext] = None,
    ) -> Mapping[str, object]:
        """Export the pipeline spec into an orchestration-friendly payload.

        Returns:
            Mapping[str, object]: Structured export payload for the pipeline spec.
        """
        return {
            'name': spec.name,
            'order': spec.ordered_step_names(),
            'edges': spec.deterministic_edges(),
            'context': {
                'run_id': context.run_id if context else None,
                'task_id': context.task_id if context else None,
                'schedule_time': context.schedule_time if context else None,
                'attempt': context.attempt if context else 1,
                'upstream_tasks': context.upstream_tasks if context else (),
            },
        }


def build_spec() -> PipelineSpec:
    """Build the sample pipeline spec."""
    return (
        pipeline(
            'a_share_daily_etl',
            metadata={
                'audit.sink': 'openlineage',
                'ownership.team': 'quant-platform',
                'pipeline.ir.hash': 'dummy-hash-etl',
            },
        )
        .steps(extract, transform)
        .build()
    )


def build_export() -> Mapping[str, object]:
    """Build a demo export payload for the pipeline spec."""
    spec = build_spec()
    adapter = DummyAdapter()
    adapter.validate(spec, strict=True)
    return adapter.export(spec, runtime_module.AdapterContext(run_id='demo'))


def build_strict_issues() -> list:
    """Build strict validation issues for the sample pipeline spec."""
    spec = build_spec()
    issues = spec.validate(
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        profile='base',
    )
    return [issue for issue in issues if issue.level != LEVEL_WARNING]


def build_mermaid() -> str:
    """Build Mermaid diagram for test compatibility."""

    @step
    def extract_bars() -> int:
        """Extract market bars."""
        return 1

    @step
    def compute_factors(value: int) -> int:
        """Compute alpha factors."""
        return value + 1

    spec = pipeline('a_share_etl').steps(extract_bars, compute_factors).build()
    return export_mermaid(spec)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Build the example summary payload.

    Returns:
        int: Summary payload for console output.
    """
    build_export()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
