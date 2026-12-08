"""Dagster projections of the archive-lake pipelines.

Responsibility: compile the archive's export and reconcile specs once and project each into
Dagster definitions.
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
from examples.data_platform.archive.pipeline import build_archive_export_spec
from examples.data_platform.archive.pipeline import build_archive_reconcile_spec

# ============================================================================
# Public API
# ============================================================================


def build_archive_dagster_projection_bundles() -> tuple[OrchestrationProjectionBundle, ...]:
    """Return the Dagster projections of the export and the reconcile pipelines, in that order."""
    return tuple(
        build_dagster_projection_bundle(compile_orchestration_source(spec, None))
        for spec in (build_archive_export_spec(), build_archive_reconcile_spec())
    )
