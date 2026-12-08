"""Integration test: the examples' Dagster code location loads in Dagster.

The projection's unit tests replace Dagster with a double, which proves what the adapter passes but
not what Dagster accepts. This test imports the code location with the locked Dagster release and
asks Dagster to validate it, so a definition that the library refuses fails the proof.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys

import dagster
import pytest

# ============================================================================
# Test Data
# ============================================================================

pytestmark = pytest.mark.integration

REPOSITORY = "examples.data_platform.stacks.dagster.repository"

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

    assert {"archive_bars_export", "archive_bars_reconcile", "hot_path_l1_skeleton"} <= jobs
    assert {"archive_bars_export_schedule", "archive_bars_reconcile_schedule"} <= schedules
    assert sensors == {"hot_path_l1_skeleton_event_sensor"}
