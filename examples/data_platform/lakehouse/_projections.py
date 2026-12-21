"""Dagster projection of the lakehouse curated export pipeline.

Responsibility: compile the lake export spec once and project it into Dagster definitions.
Usage: import from the Dagster code location and focused tests.
Boundary: compilation and projection wiring only; adapter semantics stay in platform modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_orchestration.platforms.dagster import build_dagster_projection_bundle
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle

# isort: split
from examples.data_platform.lakehouse.pipeline import build_lake_export_spec

# ============================================================================
# Public API
# ============================================================================


def build_lake_export_dagster_projection_bundle() -> OrchestrationProjectionBundle:
    """Return the Dagster projection of the lake curated export pipeline."""
    return build_dagster_projection_bundle(
        compile_orchestration_source(build_lake_export_spec(), None)
    )
