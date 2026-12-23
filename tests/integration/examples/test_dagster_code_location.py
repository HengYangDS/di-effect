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
import json
import os
import subprocess
import sys
from pathlib import Path

import dagster
import pytest

from examples.data_platform.archive.pipeline import ENV_ROOT
from examples.data_platform.lakehouse.pipeline import ENV_CATALOG
from examples.data_platform.lakehouse.pipeline import ENV_DATA
from examples.data_platform.lakehouse.pipeline import ENV_DATABASE
from examples.data_platform.lakehouse.pipeline import ENV_ENDPOINT
from examples.data_platform.lakehouse.pipeline import ENV_PASSWORD
from examples.data_platform.lakehouse.pipeline import ENV_TABLE
from examples.data_platform.lakehouse.pipeline import ENV_TIMEZONE
from examples.data_platform.lakehouse.pipeline import ENV_USER
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

REPOSITORY = "examples.data_platform.stacks.dagster.repository"
# Dagster's command loads the module in a child process; generous for a slow host.
VALIDATE_TIMEOUT_SECONDS = 120
# Every variable the archive, lakehouse and research jobs read when a run starts.
JOB_SETTINGS = (
    ENV_ROOT,
    ENV_CATALOG,
    ENV_DATA,
    ENV_TIMEZONE,
    ENV_ENDPOINT,
    ENV_USER,
    ENV_PASSWORD,
    ENV_DATABASE,
    ENV_TABLE,
)
# A fresh interpreter is the only way to be sure no earlier import reused a module built with the
# settings present.
_LOAD_RESEARCH_LOCATION = """
import json
from examples.data_platform.stacks.dagster.repository import defs

jobs = sorted(job.name for job in defs.resolve_all_job_defs())
schedules = {schedule.name: schedule.cron_schedule for schedule in defs.schedules or ()}
print(json.dumps({"jobs": jobs, "schedules": schedules}))
"""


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
        "archive_bars_reconcile",
        "daily_two_source_compare",
        "hot_path_l1_skeleton",
        "lake_bars_export",
        "research_bar_factors",
    } <= jobs
    assert {
        "archive_bars_reconcile_schedule",
        "daily_two_source_compare_schedule",
        "lake_bars_export_schedule",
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


def test_the_research_code_location_loads_without_the_job_settings() -> None:
    # The job reads its places when a run starts, so the location must load with none of them set.
    environment = {key: value for key, value in os.environ.items() if key not in JOB_SETTINGS}
    completed = subprocess.run(
        [sys.executable, "-c", _LOAD_RESEARCH_LOCATION],
        cwd=repository_root(),
        env=environment,
        capture_output=True,
        encoding="utf-8",
        timeout=VALIDATE_TIMEOUT_SECONDS,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    payload = json.loads(completed.stdout.strip().splitlines()[-1])
    assert {"lake_bars_export", "research_bar_factors"} <= set(payload["jobs"])
    factors = payload["schedules"]["research_bar_factors_schedule"]
    lake_export = payload["schedules"]["lake_bars_export_schedule"]
    reconcile = payload["schedules"]["archive_bars_reconcile_schedule"]
    _minute, _hour, day, month, weekday = factors.split()
    assert (day, month, weekday) == ("*", "*", "*")
    assert 0 < _minutes(lake_export) < _minutes(reconcile) < _minutes(factors)
