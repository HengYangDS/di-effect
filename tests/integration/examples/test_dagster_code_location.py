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
