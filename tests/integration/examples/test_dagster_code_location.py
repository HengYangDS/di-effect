"""Integration test: the examples' Dagster code location loads in Dagster.

The projection's unit tests replace Dagster with a double, which proves what the adapter passes but
not what Dagster accepts. One test lets Dagster's own command load the module as a workspace does,
without naming an attribute, so a module that Dagster refuses to load fails the proof; the other
imports the module and asserts the jobs, schedules and sensor its definitions hold.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import os
import subprocess
import sys
from pathlib import Path

import dagster
import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

REPOSITORY = "examples.data_platform.stacks.dagster.repository"
# Dagster's command loads the module in a child process; generous for a slow host.
VALIDATE_TIMEOUT_SECONDS = 120
# The three variables the research job reads when a run starts.
JOB_SETTINGS = (
    "DI_EFFECT_ARCHIVE_ROOT",
    "DI_EFFECT_DUCKLAKE_CATALOG",
    "DI_EFFECT_DUCKLAKE_DATA",
)


def _minutes(cron: str) -> int:
    """Return the minute of the day a five-field daily cron names."""
    minute, hour, *_ = cron.split()
    return int(hour) * 60 + int(minute)


# ============================================================================
# Tests
# ============================================================================


def test_the_code_location_loads_with_its_jobs_schedules_and_sensor() -> None:
    # Imported here, not at module level: a refused definition is then this test's failure rather
    # than a collection error, and no other test sees a cached instance.
    sys.modules.pop(REPOSITORY, None)
    try:
        definitions = importlib.import_module(REPOSITORY).defs
    finally:
        sys.modules.pop(REPOSITORY, None)

    dagster.Definitions.validate_loadable(definitions)
    jobs = {job.name for job in definitions.resolve_all_job_defs()}
    schedules = {schedule.name for schedule in definitions.schedules or ()}
    sensors = {sensor.name for sensor in definitions.sensors or ()}

    assert {
        "archive_bars_export",
        "archive_bars_reconcile",
        "hot_path_l1_skeleton",
        "research_bar_factors",
    } <= jobs
    assert {
        "archive_bars_export_schedule",
        "archive_bars_reconcile_schedule",
        "research_bar_factors_schedule",
    } <= schedules
    assert sensors == {"hot_path_l1_skeleton_event_sensor"}


def test_dagster_loads_the_module_as_a_code_location_without_an_attribute(tmp_path: Path) -> None:
    # A workspace that names the module without an attribute takes the one definitions object the
    # module binds; Dagster refuses a module that binds more than one.
    (tmp_path / "dagster.yaml").write_text("telemetry:\n  enabled: false\n", encoding="utf-8")

    completed = subprocess.run(
        [sys.executable, "-m", "dagster", "definitions", "validate", "-m", REPOSITORY, "-d", "."],
        cwd=repository_root(),
        env={**os.environ, "DAGSTER_HOME": str(tmp_path)},
        capture_output=True,
        encoding="utf-8",
        timeout=VALIDATE_TIMEOUT_SECONDS,
        check=False,
    )

    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_the_research_code_location_loads_without_the_job_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The job reads its places when a run starts, so the location must load with none of them set.
    for name in JOB_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    sys.modules.pop(REPOSITORY, None)
    try:
        definitions = importlib.import_module(REPOSITORY).defs
    finally:
        sys.modules.pop(REPOSITORY, None)

    jobs = {job.name for job in definitions.resolve_all_job_defs()}
    schedules = {schedule.name: schedule for schedule in definitions.schedules or ()}

    assert "research_bar_factors" in jobs
    factors = schedules["research_bar_factors_schedule"]
    reconcile = schedules["archive_bars_reconcile_schedule"]
    assert factors.cron_schedule == "0 2 * * *"
    assert _minutes(factors.cron_schedule) > _minutes(reconcile.cron_schedule)
