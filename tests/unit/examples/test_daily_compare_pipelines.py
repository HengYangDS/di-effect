"""Tests for the daily compare example: its pipeline and what its last step reports."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import examples.data_platform.compare.pipeline as pipeline_module
from di_effect_data.contract.dataset import validate_dataset_contract
from di_effect_orchestration.runtime.compilation import compile_orchestration_plan
from examples.data_platform.compare.pipeline import CLAIMS_DATASET_ID
from examples.data_platform.compare.pipeline import DAILY_BARS
from examples.data_platform.compare.pipeline import BlockedDaysError
from examples.data_platform.compare.pipeline import DayOutcome
from examples.data_platform.compare.pipeline import build_daily_compare_spec
from examples.data_platform.compare.pipeline import require_admitted
from examples.data_platform.quant._daily_two_source.steps import build_vendor_claims
from examples.data_platform.research.pipeline import ResearchSettings

# ============================================================================
# Test Data
# ============================================================================

ENVIRON = {"DI_EFFECT_DUCKLAKE_CATALOG": "ducklake:sqlite:lake", "DI_EFFECT_DUCKLAKE_DATA": "/data"}
ADMITTED = DayOutcome("2026-01-05", "pass", (), 2)
BLOCKED = DayOutcome("2026-01-02", "block", ("difference", "falsified"), 0)
FAILED = DayOutcome("2026-01-06", "error", ("KeyError: 'close'",), 0)

# ============================================================================
# Tests
# ============================================================================


def test_the_pipeline_lands_before_it_compares_and_compiles() -> None:
    spec = build_daily_compare_spec()

    assert (spec.name, spec.schedule) == ("daily_two_source_compare", "0 3 * * *")
    assert spec.step_names() == ("land_vendor_claims", "publish_daily_bars")
    assert spec.steps[1].inputs == (CLAIMS_DATASET_ID,)
    assert compile_orchestration_plan(spec, None, strict=True) is not None


def test_the_job_compares_by_a_valid_contract() -> None:
    assert validate_dataset_contract(DAILY_BARS.contract).ok


def test_the_steps_read_their_settings_when_they_run(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[tuple[object, ...]] = []
    monkeypatch.setattr(pipeline_module, "land_vendor_claims", lambda *given: ran.append(given))
    monkeypatch.setattr(
        pipeline_module, "run_daily_compare", lambda *given: ran.append(given) or (BLOCKED,)
    )
    for key, value in ENVIRON.items():
        monkeypatch.setenv(key, value)
    land, publish = build_daily_compare_spec().steps

    land.fn()
    with pytest.raises(BlockedDaysError):
        publish.fn()

    settings = ResearchSettings(catalog="ducklake:sqlite:lake", data_path="/data")
    assert ran == [(settings, build_vendor_claims()), (settings,)]


def test_every_blocked_day_is_named_with_its_reasons() -> None:
    require_admitted([ADMITTED])

    with pytest.raises(BlockedDaysError) as failure:
        require_admitted([BLOCKED, ADMITTED, FAILED])

    assert str(failure.value) == (
        "2026-01-02 block (difference, falsified); 2026-01-06 error (KeyError: 'close')"
    )


def test_a_run_with_nothing_to_compare_fails() -> None:
    with pytest.raises(BlockedDaysError, match="holds no day to compare"):
        require_admitted([])
