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
        'local_scheduler': {'running': False, 'orphan_count': 0},
        'windows_scheduler_tasks': {'detected': ['di-effect-autonomous-daily']},
        'startup_registration': {'registered': False},
    }
    assert cleanup_host_runtime_residue._has_residue(state)  # noqa: SLF001


def test_has_residue_detects_clean_state():
    state = {
        'local_scheduler': {'running': False, 'orphan_count': 0},
        'windows_scheduler_tasks': {'detected': []},
        'startup_registration': {'registered': False},
    }
    assert not cleanup_host_runtime_residue._has_residue(state)  # noqa: SLF001
