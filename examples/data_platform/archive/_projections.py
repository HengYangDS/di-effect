"""Dagster projection of the archive-lake reconciliation pipeline.

Responsibility: compile the archive reconcile spec once and project it into Dagster definitions.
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
from examples.data_platform.archive.pipeline import build_archive_reconcile_spec

# ============================================================================
# Public API
# ============================================================================


def build_archive_dagster_projection_bundle() -> OrchestrationProjectionBundle:
    """Return the Dagster projection of the archive reconcile pipeline."""
    return build_dagster_projection_bundle(
        compile_orchestration_source(build_archive_reconcile_spec(), None)
    )
