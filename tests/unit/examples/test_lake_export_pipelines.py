"""Tests for the lakehouse example: its settings, its step and its pipeline."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import date
from datetime import datetime
from typing import TYPE_CHECKING
from typing import cast
from zoneinfo import ZoneInfo

import pytest

import examples.data_platform.lakehouse.pipeline as pipeline_module
from di_effect_data.io.storage.lakehouse.export import LakeExport
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from examples.data_platform.lakehouse.pipeline import BARS_LAKE
from examples.data_platform.lakehouse.pipeline import LakeSettings
from examples.data_platform.lakehouse.pipeline import build_lake_export_spec
from examples.data_platform.lakehouse.pipeline import run_bars_export

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Test Data
# ============================================================================

ENVIRON = {
    "DI_EFFECT_DUCKLAKE_CATALOG": "ducklake:postgres:dbname=lake host=catalog",
    "DI_EFFECT_DUCKLAKE_DATA": "/lake/data",
    "DI_EFFECT_LAKE_TIMEZONE": "Asia/Shanghai",
    "DI_EFFECT_LAKE_DOLPHINDB_ENDPOINT": "warehouse:8848",
    "DI_EFFECT_LAKE_DOLPHINDB_USER": "exporter",
    "DI_EFFECT_LAKE_DOLPHINDB_PASSWORD": "placeholder",
    "DI_EFFECT_LAKE_DOLPHINDB_DATABASE": "dfs://market",
    "DI_EFFECT_LAKE_DOLPHINDB_TABLE": "bars",
}
RUN_AT = datetime(2026, 1, 6, 0, 30, tzinfo=UTC)


class FakeClient:
    closed = False

    def close(self) -> None:
        self.closed = True


class FakeSession:
    instances: list[FakeSession] = []

    def __init__(self, endpoint: str, *, user: str, password: str) -> None:
        self.arguments = (endpoint, user, password)
        self.session = FakeClient()
        FakeSession.instances.append(self)


class FakeConnection:
    closed = False

    def close(self) -> None:
        self.closed = True


def _run_step(spec: object) -> None:
    """Run the first step of a spec the way the orchestrator does: with no arguments."""
    cast("Callable[[], None]", spec.steps[0].fn)()  # type: ignore[attr-defined]


# ============================================================================
# Tests
# ============================================================================


def test_the_settings_come_from_the_environment() -> None:
    settings = LakeSettings.from_environ(ENVIRON)

    assert settings == LakeSettings(
        catalog="ducklake:postgres:dbname=lake host=catalog",
        data_path="/lake/data",
        timezone=ZoneInfo("Asia/Shanghai"),
        endpoint="warehouse:8848",
        user="exporter",
        password="placeholder",
        database="dfs://market",
        table="bars",
    )


@pytest.mark.parametrize("missing", sorted(ENVIRON))
def test_a_missing_setting_fails_naming_its_variable(missing: str) -> None:
    environ = {key: value for key, value in ENVIRON.items() if key != missing}

    with pytest.raises(RuntimeError, match=f"Missing required environment variable: {missing}"):
        LakeSettings.from_environ(environ)


@pytest.mark.parametrize(
    ("timezone", "closed"),
    [("Asia/Shanghai", date(2026, 1, 5)), ("America/New_York", date(2026, 1, 4))],
)
def test_the_last_closed_day_is_yesterday_in_the_settings_timezone(
    timezone: str,
    closed: date,
) -> None:
    settings = LakeSettings.from_environ({**ENVIRON, "DI_EFFECT_LAKE_TIMEZONE": timezone})

    assert settings.last_closed_day(RUN_AT) == closed


def test_the_export_runs_through_the_last_closed_day_and_closes_its_connection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []
    connections: list[FakeConnection] = []

    def _connect(**kwargs: object) -> FakeConnection:
        connection = FakeConnection()
        connections.append(connection)
        calls.append({"connect": kwargs})
        return connection

    def _export(
        connection: object, dataset: object, source: object, *, through: date, alias: str
    ) -> LakeExport:
        calls.append(
            {"connection": connection, "dataset": dataset, "through": through, "alias": alias}
        )
        return LakeExport(published=(through,), unchanged=())

    FakeSession.instances.clear()
    monkeypatch.setattr(pipeline_module, "connect_ducklake", _connect)
    monkeypatch.setattr(pipeline_module, "DolphinDbSession", FakeSession)
    monkeypatch.setattr(pipeline_module, "export_lake", _export)
    settings = LakeSettings.from_environ(ENVIRON)

    result = run_bars_export(settings, now=RUN_AT)

    assert result.published == (date(2026, 1, 5),)
    assert calls[0] == {
        "connect": {"catalog": settings.catalog, "data_path": settings.data_path, "alias": "lake"}
    }
    export = calls[1]
    assert export["connection"] is connections[0]
    assert export["dataset"] is not None
    assert getattr(export["dataset"], "qualified", None) == "curated.bars"  # noqa: B009
    assert getattr(export["dataset"], "time_zone", None) == "Asia/Shanghai"  # noqa: B009
    assert (export["through"], export["alias"]) == (date(2026, 1, 5), "lake")
    (session,) = FakeSession.instances
    assert session.arguments == ("warehouse:8848", "exporter", "placeholder")
    assert session.session.closed
    assert connections[0].closed


def test_the_pipeline_compiles_with_its_daily_schedule() -> None:
    spec = build_lake_export_spec()

    assert (spec.name, spec.schedule) == ("lake_bars_export", "30 0 * * *")
    assert spec.step_names() == ("export_bars",)
    assert compile_orchestration_plan(spec, None, strict=True) is not None


def test_the_step_reads_its_settings_when_it_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[LakeSettings] = []
    monkeypatch.setattr(pipeline_module, "run_bars_export", ran.append)
    for key, value in ENVIRON.items():
        monkeypatch.setenv(key, value)
    step = cast("Callable[[], None]", build_lake_export_spec().steps[0].fn)

    step()

    assert ran == [LakeSettings.from_environ(ENVIRON)]
    monkeypatch.delenv("DI_EFFECT_LAKE_DOLPHINDB_TABLE")
    with pytest.raises(RuntimeError, match="DI_EFFECT_LAKE_DOLPHINDB_TABLE"):
        step()


def test_the_bars_table_is_declared_in_the_curated_namespace() -> None:
    assert (BARS_LAKE.namespace, BARS_LAKE.qualified) == ("curated", "curated.bars")
    assert tuple(column.name for column in BARS_LAKE.columns) == (
        "instrument",
        "ts",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "amount",
        "dt",
    )
    assert (BARS_LAKE.partition_column, BARS_LAKE.time_zone) == ("dt", "Asia/Shanghai")
