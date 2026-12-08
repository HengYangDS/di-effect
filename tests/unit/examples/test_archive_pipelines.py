"""Tests for the archive-lake example: its settings, its steps and its pipelines."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import date
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

import pytest

import examples.data_platform.archive.pipeline as pipeline_module
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.export import ArchiveExport
from di_effect_data.io.storage.archive.reconcile import ArchiveFinding
from di_effect_data.io.storage.archive.reconcile import ArchiveReconciliation
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from examples.data_platform.archive.pipeline import BARS_ARCHIVE
from examples.data_platform.archive.pipeline import ArchiveSettings
from examples.data_platform.archive.pipeline import build_archive_export_spec
from examples.data_platform.archive.pipeline import build_archive_reconcile_spec
from examples.data_platform.archive.pipeline import run_bars_export
from examples.data_platform.archive.pipeline import run_bars_reconcile

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Test Data
# ============================================================================

ENVIRON = {
    "DI_EFFECT_ARCHIVE_ROOT": "/archive",
    "DI_EFFECT_ARCHIVE_TIMEZONE": "Asia/Shanghai",
    "DI_EFFECT_ARCHIVE_DOLPHINDB_ENDPOINT": "warehouse:8848",
    "DI_EFFECT_ARCHIVE_DOLPHINDB_USER": "archiver",
    "DI_EFFECT_ARCHIVE_DOLPHINDB_PASSWORD": "placeholder",
    "DI_EFFECT_ARCHIVE_DOLPHINDB_DATABASE": "dfs://market",
    "DI_EFFECT_ARCHIVE_DOLPHINDB_TABLE": "bars",
}
RUN_AT = datetime(2026, 1, 6, 0, 30, tzinfo=UTC)


class FakeClient:
    closed = False

    def close(self) -> None:
        self.closed = True


class FakeSession:
    instances: list["FakeSession"] = []

    def __init__(self, endpoint: str, *, user: str, password: str) -> None:
        self.arguments = (endpoint, user, password)
        self.session = FakeClient()
        FakeSession.instances.append(self)


def _run_step(spec: object) -> None:
    """Run the first step of a spec the way the orchestrator does: with no arguments."""
    cast("Callable[[], None]", spec.steps[0].fn)()  # type: ignore[attr-defined]


# ============================================================================
# Tests
# ============================================================================


def test_the_settings_come_from_the_environment() -> None:
    settings = ArchiveSettings.from_environ(ENVIRON)

    assert settings.root == Path("/archive")
    assert (settings.endpoint, settings.database, settings.table) == (
        "warehouse:8848",
        "dfs://market",
        "bars",
    )


@pytest.mark.parametrize("missing", sorted(ENVIRON))
def test_a_missing_setting_fails_naming_its_variable(missing: str) -> None:
    environ = {key: value for key, value in ENVIRON.items() if key != missing}

    with pytest.raises(RuntimeError, match=f"Missing required environment variable: {missing}"):
        ArchiveSettings.from_environ(environ)


@pytest.mark.parametrize(
    ("timezone", "closed"),
    [("Asia/Shanghai", date(2026, 1, 5)), ("America/New_York", date(2026, 1, 4))],
)
def test_the_last_closed_day_is_yesterday_in_the_settings_timezone(
    timezone: str,
    closed: date,
) -> None:
    settings = ArchiveSettings.from_environ({**ENVIRON, "DI_EFFECT_ARCHIVE_TIMEZONE": timezone})

    assert settings.last_closed_day(RUN_AT) == closed


def test_the_export_runs_through_the_last_closed_day_and_closes_its_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, object]] = []

    def _export(dataset: object, source: object, root: object, *, through: date) -> ArchiveExport:
        calls.append({"dataset": dataset, "source": source, "root": root, "through": through})
        return ArchiveExport(published=(through,), unchanged=())

    FakeSession.instances.clear()
    monkeypatch.setattr(pipeline_module, "DolphinDbSession", FakeSession)
    monkeypatch.setattr(pipeline_module, "export_archive", _export)

    result = run_bars_export(ArchiveSettings.from_environ(ENVIRON), now=RUN_AT)

    assert result.published == (date(2026, 1, 5),)
    (call,) = calls
    assert call["dataset"] is BARS_ARCHIVE
    assert call["root"] == Path("/archive")
    (session,) = FakeSession.instances
    assert session.arguments == ("warehouse:8848", "archiver", "placeholder")
    assert session.session.closed


def test_a_reconciliation_that_is_not_clean_fails_the_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    finding = ArchiveFinding(day=date(2026, 1, 2), kind="unreadable", detail="bad footer")
    unclean = ArchiveReconciliation(checked=(date(2026, 1, 2),), findings=(finding,))
    monkeypatch.setattr(pipeline_module, "reconcile_archive", lambda _dataset, _root: unclean)

    with pytest.raises(ArchiveError, match="2026-01-02 unreadable: bad footer"):
        run_bars_reconcile(ArchiveSettings.from_environ(ENVIRON))


def test_a_clean_reconciliation_is_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    clean = ArchiveReconciliation(checked=(date(2026, 1, 2),), findings=())
    monkeypatch.setattr(pipeline_module, "reconcile_archive", lambda _dataset, _root: clean)

    assert run_bars_reconcile(ArchiveSettings.from_environ(ENVIRON)) is clean


def test_the_pipelines_compile_with_their_daily_schedules() -> None:
    export_spec = build_archive_export_spec()
    reconcile_spec = build_archive_reconcile_spec()

    assert (export_spec.name, export_spec.schedule) == ("archive_bars_export", "30 0 * * *")
    assert (reconcile_spec.name, reconcile_spec.schedule) == (
        "archive_bars_reconcile",
        "30 1 * * *",
    )
    assert export_spec.step_names() == ("export_bars",)
    assert reconcile_spec.step_names() == ("reconcile_bars",)
    for spec in (export_spec, reconcile_spec):
        assert compile_orchestration_plan(spec, None, strict=True) is not None


def test_each_step_reads_its_settings_when_it_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[str] = []
    monkeypatch.setattr(pipeline_module, "run_bars_export", lambda _settings: ran.append("export"))
    monkeypatch.setattr(
        pipeline_module, "run_bars_reconcile", lambda _settings: ran.append("reconcile")
    )
    for key, value in ENVIRON.items():
        monkeypatch.setenv(key, value)

    _run_step(build_archive_export_spec())
    _run_step(build_archive_reconcile_spec())

    assert ran == ["export", "reconcile"]
    monkeypatch.delenv("DI_EFFECT_ARCHIVE_ROOT")
    with pytest.raises(RuntimeError, match="DI_EFFECT_ARCHIVE_ROOT"):
        _run_step(build_archive_export_spec())
