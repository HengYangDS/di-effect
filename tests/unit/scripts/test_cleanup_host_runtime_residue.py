"""Tests for scripts.maintenance.cleanup_host_runtime_residue helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import cleanup_host_runtime_residue

# ============================================================================
# Tests
# ============================================================================


def test_has_residue_detects_windows_scheduler_tasks():
    state = {
        'local_scheduler': {
            'running': False,
            'orphan_count': 0,
            'legacy_files_present': [],
            'startup_files_present': [],
        },
        'windows_scheduler_tasks': {'supported': True, 'query_exit_code': 0, 'detected': ['x']},
    }
    assert cleanup_host_runtime_residue._has_residue(state)  # noqa: SLF001


def test_has_residue_detects_clean_state():
    state = {
        'local_scheduler': {
            'running': False,
            'orphan_count': 0,
            'legacy_files_present': [],
            'startup_files_present': [],
        },
        'windows_scheduler_tasks': {'supported': True, 'query_exit_code': 0, 'detected': []},
    }
    assert not cleanup_host_runtime_residue._has_residue(state)  # noqa: SLF001


def test_has_residue_detects_legacy_files():
    state = {
        'local_scheduler': {
            'running': False,
            'orphan_count': 0,
            'legacy_files_present': ['var/artifacts/autonomy/heartbeat.json'],
            'startup_files_present': [],
        },
        'windows_scheduler_tasks': {'supported': False, 'query_exit_code': 0, 'detected': []},
    }
    assert cleanup_host_runtime_residue._has_residue(state)  # noqa: SLF001
