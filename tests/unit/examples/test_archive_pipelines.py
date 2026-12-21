"""Tests for the archive-lake example: its settings, its step and its one pipeline."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

import pytest

import examples.data_platform.archive.pipeline as pipeline_module
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_data.io.storage.archive.reconcile import ArchiveFinding
from di_effect_data.io.storage.archive.reconcile import ArchiveReconciliation
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from examples.data_platform.archive import _projections
from examples.data_platform.archive.pipeline import ArchiveSettings
from examples.data_platform.archive.pipeline import build_archive_reconcile_spec
from examples.data_platform.archive.pipeline import run_bars_reconcile

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Test Data
# ============================================================================

ENVIRON = {"DI_EFFECT_ARCHIVE_ROOT": "/archive"}


def _run_step(spec: object) -> None:
    """Run the first step of a spec the way the orchestrator does: with no arguments."""
    cast("Callable[[], None]", spec.steps[0].fn)()  # type: ignore[attr-defined]


# ============================================================================
# Tests
# ============================================================================


def test_the_settings_come_from_the_environment() -> None:
    settings = ArchiveSettings.from_environ(ENVIRON)

    assert settings.root == Path("/archive")


def test_a_missing_setting_fails_naming_its_variable() -> None:
    with pytest.raises(
        RuntimeError, match="Missing required environment variable: DI_EFFECT_ARCHIVE_ROOT"
    ):
        ArchiveSettings.from_environ({})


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


def test_only_the_reconcile_pipeline_is_built() -> None:
    spec = build_archive_reconcile_spec()

    assert (spec.name, spec.schedule) == ("archive_bars_reconcile", "30 1 * * *")
    assert spec.step_names() == ("reconcile_bars",)
    assert compile_orchestration_plan(spec, None, strict=True) is not None
    built = {
        name
        for name in dir(pipeline_module)
        if name.startswith("build_") and name.endswith("_spec")
    }
    assert built == {"build_archive_reconcile_spec"}
    assert _projections.build_archive_dagster_projection_bundle() is not None


def test_the_step_reads_its_settings_when_it_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[ArchiveSettings] = []
    monkeypatch.setattr(pipeline_module, "run_bars_reconcile", ran.append)
    for key, value in ENVIRON.items():
        monkeypatch.setenv(key, value)

    _run_step(build_archive_reconcile_spec())

    assert ran == [ArchiveSettings.from_environ(ENVIRON)]
    monkeypatch.delenv("DI_EFFECT_ARCHIVE_ROOT")
    with pytest.raises(RuntimeError, match="DI_EFFECT_ARCHIVE_ROOT"):
        _run_step(build_archive_reconcile_spec())
