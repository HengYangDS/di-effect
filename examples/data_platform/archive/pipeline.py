"""Archive-lake reconciliation spec source.

Responsibility:
    Declare the bars dataset of the frozen archive lake, read the archive's root from the
    environment, and build the daily pipeline that reconciles the archive.
Usage:
    Import the spec builder from the projection helpers; Dagster runs the step through the
    examples' code location. The settings are read when a step runs, never at import.
Boundary:
    Spec construction and the step body only; the archive's contract stays in
    ``di_effect_data.io.storage.archive``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from attrs import frozen

from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.reconcile import ArchiveReconciliation
from di_effect_data.io.storage.archive.reconcile import reconcile_archive
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_stdlib.config.env import require_env

# ============================================================================
# Types and Constants
# ============================================================================

BARS_ARCHIVE = ArchiveDataset(
    name="bars",
    partition_column="dt",
    columns=(
        ArchiveColumn("instrument", "string"),
        ArchiveColumn("ts", "timestamp", unit="ms"),
        ArchiveColumn("open", "double", scale=4),
        ArchiveColumn("high", "double", scale=4),
        ArchiveColumn("low", "double", scale=4),
        ArchiveColumn("close", "double", scale=4),
        ArchiveColumn("volume", "integer"),
        ArchiveColumn("amount", "double", scale=2),
    ),
    order=("instrument", "ts"),
    watermark="ts",
)
BARS_DATASET_ID = "ds://archive/bars"
# Cron in UTC, daily: reconciliation reads the frozen archive, which receives no export.
RECONCILE_SCHEDULE = "30 1 * * *"

ENV_ROOT = "DI_EFFECT_ARCHIVE_ROOT"


@frozen
class ArchiveSettings:
    """Where the frozen archive lives."""

    root: Path

    @classmethod
    def from_environ(cls, environ: Mapping[str, str] | None = None) -> ArchiveSettings:
        """Read every setting from the environment; a missing one fails naming its variable."""
        values = os.environ if environ is None else environ
        return cls(
            root=Path(str(require_env(ENV_ROOT, environ=values, case_insensitive=False))),
        )


# ============================================================================
# Public API
# ============================================================================


def run_bars_reconcile(settings: ArchiveSettings) -> ArchiveReconciliation:
    """Reconcile the bars archive, raising when it is not clean so the run fails.

    Raises:
        ArchiveError: A partition disagrees with the manifest; the message lists each finding.
    """
    report = reconcile_archive(BARS_ARCHIVE, settings.root)
    if not report.clean:
        findings = "; ".join(
            f"{finding.day.isoformat()} {finding.kind}: {finding.detail}"
            for finding in report.findings
        )
        raise ArchiveError(f"the bars archive is not clean: {findings}")
    return report


def build_archive_reconcile_spec() -> PipelineSpec:
    """Build the daily pipeline that reconciles the frozen bars archive."""

    @step(
        name="reconcile_bars",
        inputs=(BARS_DATASET_ID,),
        outputs=("ds://archive/bars_reconciliation",),
    )
    def _reconcile_bars(_bars: object = None) -> None:
        # Dagster hands each step the outputs of the steps that it depends on.
        run_bars_reconcile(ArchiveSettings.from_environ())

    return (
        pipeline("archive_bars_reconcile", metadata=_catalog_metadata())
        .schedule(RECONCILE_SCHEDULE)
        .steps(_step_callable(_reconcile_bars))
        .build()
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _catalog_metadata() -> dict[str, object]:
    """Return the catalog metadata the pipeline carries.

    The step reads through the archive package itself, so it declares no connector metadata for the
    kit to run.
    """
    return {
        "catalog.name": "archive_bars",
        "catalog.owner": "data-platform",
        "dataset.id": BARS_DATASET_ID,
        "ownership.team": "data-platform",
        "release.version": "2026.12",
    }


def _step_callable(value: object) -> Callable[..., object]:
    """Return a decorator-produced step as a callable for static analyzers."""
    return cast("Callable[..., object]", value)
