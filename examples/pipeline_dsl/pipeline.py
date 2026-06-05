"""Pipeline DSL spec and projection example.

Responsibility:
    Demonstrate declarative PipelineSpec authoring, validation, Mermaid export, and adapter export.
Usage:
    Run with ``di-effect repo workflow examples --example examples.pipeline_dsl.pipeline``.
Boundary:
    Pipeline DSL projection only; provider runtime execution stays in adapter-specific packages.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

import di_effect_data.runtime.context as runtime_module
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.plan.render import export_mermaid
from di_effect_data.pipeline.spec.core import PipelineSpec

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
    """Example adapter projecting one already-validated pipeline spec."""

    def export(
        self,
        spec: PipelineSpec,
        context: runtime_module.AdapterContext | None = None,
    ) -> Mapping[str, object]:
        """Export the pipeline spec into an orchestration-friendly payload."""
        graph_projection = spec.graph_projection()
        return {
            'name': spec.name,
            'order': graph_projection['order'],
            'edges': graph_projection['edges'],
            'roots': graph_projection['roots'],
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
                'ownership.team': 'quant-research',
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
    spec.validate(
        registry=DEFAULT_METADATA_REGISTRY,
        strict=True,
        profile='base',
    )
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
        """Return one placeholder extract payload for the Mermaid demo."""
        return 1

    @step
    def compute_factors(value: int) -> int:
        """Return one placeholder transform payload for the Mermaid demo."""
        return value + 1

    spec = pipeline('a_share_etl').steps(extract_bars, compute_factors).build()
    return export_mermaid(spec)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Build the example export and return a process exit code."""
    build_export()
    return 0


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
