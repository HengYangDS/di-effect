"""Lakehouse curated export spec source.

Responsibility:
    Declare the curated bars table of the lake, read the lake catalog and warehouse settings from
    the environment, and build the daily pipeline that exports closed days into the curated
    namespace.
Usage:
    Import the spec builder from the projection helpers; Dagster runs the step through the
    examples' code location. The settings are read when a step runs, never at import.
Boundary:
    Spec construction and the step body only; the lakehouse contract stays in
    ``di_effect_data.io.storage.lakehouse``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from datetime import date
from datetime import datetime
from datetime import timedelta
from zoneinfo import ZoneInfo

from attrs import evolve
from attrs import frozen

from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_core.typing.dynamic import DynamicValue
from di_effect_data.io.connectors.database.dolphindb.lakehouse import DolphinDbLakeSource
from di_effect_data.io.storage.ducklake import connect_ducklake
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn
from di_effect_data.io.storage.lakehouse.dataset import LakeDataset
from di_effect_data.io.storage.lakehouse.export import LakeExport
from di_effect_data.io.storage.lakehouse.export import export_lake
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step
from di_effect_data.pipeline.spec.core import PipelineSpec
from di_effect_stdlib.config.env import require_env

# ============================================================================
# Types and Constants
# ============================================================================

BARS_LAKE = LakeDataset(
    name="bars",
    namespace="curated",
    partition_column="dt",
    columns=(
        LakeColumn("instrument", "string"),
        LakeColumn("ts", "timestamp", unit="ms"),
        LakeColumn("open", "double", scale=4),
        LakeColumn("high", "double", scale=4),
        LakeColumn("low", "double", scale=4),
        LakeColumn("close", "double", scale=4),
        LakeColumn("volume", "integer"),
        LakeColumn("amount", "double", scale=2),
        LakeColumn("dt", "date"),
    ),
    order=("instrument", "ts"),
    watermark="ts",
    time_zone="Asia/Shanghai",
)
BARS_LAKE_DATASET_ID = "ds://lake/curated/bars"
# Cron in UTC; the export runs after the warehouse has closed the previous day in the configured
# timezone, and the research job derives its factors an hour and a half later.
EXPORT_SCHEDULE = "30 0 * * *"

ENV_CATALOG = "DI_EFFECT_DUCKLAKE_CATALOG"
ENV_DATA = "DI_EFFECT_DUCKLAKE_DATA"
ENV_TIMEZONE = "DI_EFFECT_LAKE_TIMEZONE"
ENV_ENDPOINT = "DI_EFFECT_LAKE_DOLPHINDB_ENDPOINT"
ENV_USER = "DI_EFFECT_LAKE_DOLPHINDB_USER"
ENV_PASSWORD = "DI_EFFECT_LAKE_DOLPHINDB_PASSWORD"  # noqa: S105 - the variable's name, not a value
ENV_DATABASE = "DI_EFFECT_LAKE_DOLPHINDB_DATABASE"
ENV_TABLE = "DI_EFFECT_LAKE_DOLPHINDB_TABLE"

_ALIAS = "lake"


@frozen
class LakeSettings:
    """Where the lake catalog is, where the warehouse is, and when a day closes."""

    catalog: str
    data_path: str
    timezone: ZoneInfo
    endpoint: str
    user: str
    password: str
    database: str
    table: str

    @classmethod
    def from_environ(cls, environ: Mapping[str, str] | None = None) -> LakeSettings:
        """Read every setting from the environment; a missing one fails naming its variable."""
        values = os.environ if environ is None else environ

        def required(key: str) -> str:
            return str(require_env(key, environ=values, case_insensitive=False))

        return cls(
            catalog=required(ENV_CATALOG),
            data_path=required(ENV_DATA),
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


def run_bars_export(settings: LakeSettings, *, now: datetime | None = None) -> LakeExport:
    """Export every closed day of bars into the lake's curated namespace."""
    session = DolphinDbSession(settings.endpoint, user=settings.user, password=settings.password)
    try:
        connection: DynamicValue = connect_ducklake(
            catalog=settings.catalog, data_path=settings.data_path, alias=_ALIAS
        )
        try:
            source = DolphinDbLakeSource(session, database=settings.database, table=settings.table)
            dataset = evolve(BARS_LAKE, time_zone=settings.timezone.key)
            return export_lake(
                connection,
                dataset,
                source,
                through=settings.last_closed_day(now),
                alias=_ALIAS,
            )
        finally:
            connection.close()
    finally:
        _close(session)


def build_lake_export_spec() -> PipelineSpec:
    """Build the daily pipeline that exports bars into the lake's curated namespace."""

    @step(name="export_bars", outputs=(BARS_LAKE_DATASET_ID,))
    def _export_bars() -> None:
        run_bars_export(LakeSettings.from_environ())

    return (
        pipeline("lake_bars_export", metadata=_catalog_metadata())
        .schedule(EXPORT_SCHEDULE)
        .steps(_export_bars)
        .build()
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _catalog_metadata() -> dict[str, object]:
    """Return the catalog metadata the pipeline carries.

    The step reads and writes through the lakehouse package itself, so it declares no connector
    metadata for the kit to run.
    """
    return {
        "catalog.name": "lake_bars",
        "catalog.owner": "data-platform",
        "dataset.id": BARS_LAKE_DATASET_ID,
        "ownership.team": "data-platform",
        "release.version": "2026.12",
    }


def _close(session: DolphinDbSession) -> None:
    """Close the client connection a session wraps."""
    close = getattr(session.session, "close", None)
    if callable(close):
        close()
