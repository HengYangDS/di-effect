"""Tests for the research-lake example: its settings, its pipeline and the job's refusals."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

import pytest

import examples.data_platform.research.pipeline as pipeline_module
from di_effect_data.io.storage.archive.dataset import ArchiveError
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from examples.data_platform.research.pipeline import ResearchSettings
from examples.data_platform.research.pipeline import build_bar_factors_spec
from examples.data_platform.research.pipeline import derive_bar_factors

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Test Data
# ============================================================================

ENVIRON = {
    "DI_EFFECT_ARCHIVE_ROOT": "/archive",
    "DI_EFFECT_DUCKLAKE_CATALOG": "ducklake:postgres:dbname=lake host=catalog",
    "DI_EFFECT_DUCKLAKE_DATA": "/lake/data",
}


class UntouchedConnection:
    """A connection the job must not use before it has refused its input."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(f"the connection was used: {name}")


# ============================================================================
# Tests
# ============================================================================


def test_the_settings_come_from_the_environment() -> None:
    settings = ResearchSettings.from_environ(ENVIRON)

    assert settings == ResearchSettings(
        archive_root=Path("/archive"),
        catalog="ducklake:postgres:dbname=lake host=catalog",
        data_path="/lake/data",
    )


@pytest.mark.parametrize("missing", sorted(ENVIRON))
def test_a_missing_setting_fails_naming_its_variable(missing: str) -> None:
    environ = {key: value for key, value in ENVIRON.items() if key != missing}

    with pytest.raises(RuntimeError, match=f"Missing required environment variable: {missing}"):
        ResearchSettings.from_environ(environ)


def test_the_pipeline_compiles_with_its_daily_schedule() -> None:
    spec = build_bar_factors_spec()

    assert (spec.name, spec.schedule) == ("research_bar_factors", "0 2 * * *")
    assert spec.step_names() == ("derive_bar_factors",)
    assert compile_orchestration_plan(spec, None, strict=True) is not None


def test_the_step_reads_its_settings_when_it_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[ResearchSettings] = []
    monkeypatch.setattr(pipeline_module, "run_bar_factors", ran.append)
    for key, value in ENVIRON.items():
        monkeypatch.setenv(key, value)
    step = cast("Callable[[], None]", build_bar_factors_spec().steps[0].fn)

    step()

    assert ran == [ResearchSettings.from_environ(ENVIRON)]
    monkeypatch.delenv("DI_EFFECT_DUCKLAKE_CATALOG")
    with pytest.raises(RuntimeError, match="DI_EFFECT_DUCKLAKE_CATALOG"):
        step()


def test_an_archive_without_a_manifest_is_refused_before_the_catalog_is_read(
    tmp_path: Path,
) -> None:
    with pytest.raises(ArchiveError, match="no manifest"):
        derive_bar_factors(UntouchedConnection(), tmp_path)


def test_a_dataset_that_is_not_an_identifier_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="dataset"):
        derive_bar_factors(UntouchedConnection(), tmp_path, dataset="factors; DROP TABLE x")
