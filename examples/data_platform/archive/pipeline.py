"""Archive-lake export and reconciliation spec source.

Responsibility:
    Declare the bars dataset of the archive lake, read the archive's settings from the environment,
    and build the two daily pipelines that export bars from DolphinDB and reconcile the archive.
Usage:
    Import the spec builders from the projection helpers; Dagster runs the steps through the
    examples' code location. The settings are read when a step runs, never at import.
Boundary:
    Spec construction and the two step bodies only; the archive's contract stays in
    ``di_effect_data.io.storage.archive``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Callable
from collections.abc import Mapping
from datetime import date
from datetime import datetime
from datetime import timedelta
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

from attrs import frozen

from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_data.io.connectors.database.dolphindb.archive import DolphinDbArchiveSource
from di_effect_data.io.storage.archive.dataset import ArchiveColumn
from di_effect_data.io.storage.archive.dataset import ArchiveDataset
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.export import ArchiveExport
from di_effect_data.io.storage.archive.export import export_archive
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
# Cron in UTC. The export runs after the warehouse has closed the previous day in the configured
# timezone; the reconciliation runs an hour later, so a failure of either shows in its own run.
EXPORT_SCHEDULE = "30 0 * * *"
RECONCILE_SCHEDULE = "30 1 * * *"

ENV_ROOT = "DI_EFFECT_ARCHIVE_ROOT"
ENV_TIMEZONE = "DI_EFFECT_ARCHIVE_TIMEZONE"
ENV_ENDPOINT = "DI_EFFECT_ARCHIVE_DOLPHINDB_ENDPOINT"
ENV_USER = "DI_EFFECT_ARCHIVE_DOLPHINDB_USER"
ENV_PASSWORD = "DI_EFFECT_ARCHIVE_DOLPHINDB_PASSWORD"  # noqa: S105 - the variable's name, not a value
ENV_DATABASE = "DI_EFFECT_ARCHIVE_DOLPHINDB_DATABASE"
ENV_TABLE = "DI_EFFECT_ARCHIVE_DOLPHINDB_TABLE"


@frozen
class ArchiveSettings:
    """Where the archive lives, where the warehouse is, and when a day closes."""

    root: Path
    timezone: ZoneInfo
    endpoint: str
    user: str
    password: str
    database: str
    table: str

    @classmethod
    def from_environ(cls, environ: Mapping[str, str] | None = None) -> "ArchiveSettings":
        """Read every setting from the environment; a missing one fails naming its variable."""
        values = os.environ if environ is None else environ

        def required(key: str) -> str:
            return str(require_env(key, environ=values, case_insensitive=False))

        return cls(
            root=Path(required(ENV_ROOT)),
            timezone=ZoneInfo(required(ENV_TIMEZONE)),
            endpoint=required(ENV_ENDPOINT),
            user=required(ENV_USER),
            password=required(ENV_PASSWORD),
            database=required(ENV_DATABASE),
            table=required(ENV_TABLE),
        )

    def last_closed_day(self, now: datetime | None = None) -> date:
        """Return yesterday in the settings' timezone, the last day the warehouse has closed."""
        current = now.astimezone(self.timezone) if now is not None else datetime.now(self.timezone)
        return current.date() - timedelta(days=1)


# ============================================================================
# Public API
# ============================================================================


def run_bars_export(settings: ArchiveSettings, *, now: datetime | None = None) -> ArchiveExport:
    """Export every closed day of bars the archive does not list yet."""
    session = DolphinDbSession(settings.endpoint, user=settings.user, password=settings.password)
    try:
        source = DolphinDbArchiveSource(session, database=settings.database, table=settings.table)
        return export_archive(
            BARS_ARCHIVE,
            source,
            settings.root,
            through=settings.last_closed_day(now),
        )
    finally:
        _close(session)


def run_bars_reconcile(settings: ArchiveSettings) -> ArchiveReconciliation:
    """Reconcile the bars archive, raising when it is not clean so the run fails.

    Raises:
        ArchiveError: A partition was quarantined; the message lists each finding.
    """
    report = reconcile_archive(BARS_ARCHIVE, settings.root)
    if not report.clean:
        findings = "; ".join(
            f"{finding.day.isoformat()} {finding.kind}: {finding.detail}"
            for finding in report.findings
        )
        raise ArchiveError(f"the bars archive is not clean: {findings}")
    return report


def build_archive_export_spec() -> PipelineSpec:
    """Build the daily pipeline that exports bars into the archive."""

    @step(name="export_bars", outputs=(BARS_DATASET_ID,))
    def _export_bars() -> None:
        run_bars_export(ArchiveSettings.from_environ())

    return (
        pipeline("archive_bars_export", metadata=_catalog_metadata())
        .schedule(EXPORT_SCHEDULE)
        .steps(_step_callable(_export_bars))
        .build()
    )


def build_archive_reconcile_spec() -> PipelineSpec:
    """Build the daily pipeline that reconciles the bars archive."""

    @step(
        name="reconcile_bars",
        inputs=(BARS_DATASET_ID,),
        outputs=("ds://archive/bars_reconciliation",),
    )
    def _reconcile_bars() -> None:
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
    """Return the catalog metadata both pipelines carry.

    The steps read and write through the archive package themselves, so they declare no connector
    metadata for the kit to run.
    """
    return {
        "catalog.name": "archive_bars",
        "catalog.owner": "data-platform",
        "dataset.id": BARS_DATASET_ID,
        "ownership.team": "data-platform",
        "release.version": "2026.12",
    }


def _close(session: DolphinDbSession) -> None:
    """Close the client connection a session wraps."""
    close = getattr(session.session, "close", None)
    if callable(close):
        close()


def _step_callable(value: object) -> Callable[..., object]:
    """Return a decorator-produced step as a callable for static analyzers."""
    return cast("Callable[..., object]", value)
