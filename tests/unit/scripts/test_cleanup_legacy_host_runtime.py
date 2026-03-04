"""Tests for scripts.maintenance.cleanup_legacy_host_runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import cleanup_legacy_host_runtime

# ============================================================================
# Tests
# ============================================================================


def test_has_residue_detects_legacy_scheduler_tasks():
    state = {
        'local_scheduler': {'running': False, 'orphan_count': 0},
        'legacy_windows_scheduler_tasks': {'detected': ['di-effect-autonomous-daily']},
        'startup_registration': {'registered': False},
    }
    assert cleanup_legacy_host_runtime._has_residue(state)  # noqa: SLF001


def test_has_residue_detects_clean_state():
    state = {
        'local_scheduler': {'running': False, 'orphan_count': 0},
        'legacy_windows_scheduler_tasks': {'detected': []},
        'startup_registration': {'registered': False},
    }
    assert not cleanup_legacy_host_runtime._has_residue(state)  # noqa: SLF001
