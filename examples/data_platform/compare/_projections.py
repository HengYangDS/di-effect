"""Dagster projection of the daily two-source compare.

Responsibility: Compile the compare spec and project it into Dagster definitions.
Usage: Imported by the examples' Dagster code location.
Boundary: Projection only; the job lives in ``pipeline.py``.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_orchestration.platforms.dagster import build_dagster_projection_bundle
from di_effect_orchestration.runtime.compilation import compile_orchestration_source
from di_effect_orchestration.runtime.projection_bundle import OrchestrationProjectionBundle

# isort: split
from examples.data_platform.compare.pipeline import build_daily_compare_spec

# ============================================================================
# Public API
# ============================================================================


def build_compare_dagster_projection_bundle() -> OrchestrationProjectionBundle:
    """Return the Dagster projection of the daily two-source compare."""
    return build_dagster_projection_bundle(
        compile_orchestration_source(build_daily_compare_spec(), None)
    )
