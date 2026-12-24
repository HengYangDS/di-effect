"""Tests for the research-lake example: its settings, its pipeline and the job's refusals."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from typing import TYPE_CHECKING
from typing import cast

import pytest

import examples.data_platform.research.pipeline as pipeline_module
from di_effect_data.io.storage.lakehouse.dataset import LakeError
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from examples.data_platform.lakehouse.pipeline import BARS_LAKE_DATASET_ID
from examples.data_platform.research.pipeline import FACTORS_LAKE
from examples.data_platform.research.pipeline import ResearchSettings
from examples.data_platform.research.pipeline import build_bar_factors_spec
from examples.data_platform.research.pipeline import derive_bar_factors
from examples.data_platform.research.pipeline import run_bar_factors
from tests._lakehouse import LakeConnection

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Test Data
# ============================================================================

ENVIRON = {
    "DI_EFFECT_DUCKLAKE_CATALOG": "ducklake:postgres:dbname=lake host=catalog",
    "DI_EFFECT_DUCKLAKE_DATA": "/lake/data",
}


# ============================================================================
# Tests
# ============================================================================


def test_the_settings_come_from_the_environment() -> None:
    settings = ResearchSettings.from_environ(ENVIRON)

    assert settings == ResearchSettings(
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
    (step,) = spec.steps
    assert step.inputs == (BARS_LAKE_DATASET_ID,)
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


def test_the_factor_table_is_declared_in_the_research_namespace() -> None:
    assert (FACTORS_LAKE.namespace, FACTORS_LAKE.qualified) == (
        "research",
        "research.bar_factors_daily",
    )


def test_a_catalog_without_the_export_manifest_is_refused() -> None:
    with pytest.raises(LakeError, match="holds no lake_export_manifest"):
        derive_bar_factors(LakeConnection())


def test_a_dataset_that_is_not_an_identifier_is_refused() -> None:
    with pytest.raises(ValueError, match="dataset name must be a plain identifier"):
        derive_bar_factors(LakeConnection(), dataset="factors; DROP TABLE x")


def test_the_chosen_days_are_grouped_into_batches_by_bars() -> None:
    days = [date(2027, 1, 4), date(2027, 1, 5), date(2027, 1, 6), date(2027, 1, 7)]
    chosen = dict(zip(days, (120, 120, 120, 120), strict=True))

    assert pipeline_module._batch_days(chosen, 240) == [(days[0], days[1]), (days[2], days[3])]
    assert pipeline_module._batch_days(chosen, 480) == [tuple(days)]
    assert pipeline_module._batch_days({days[0]: 300, days[1]: 120, days[2]: 300}, 240) == [
        (days[0],),
        (days[1],),
        (days[2],),
    ]
    assert pipeline_module._batch_days({}, 240) == []


def test_a_batch_budget_must_be_a_positive_integer() -> None:
    settings = ResearchSettings.from_environ(ENVIRON)
    for budget in (0, -1, True):
        with pytest.raises(ValueError, match="batch_bars must be a positive integer"):
            run_bar_factors(settings, batch_bars=budget)
