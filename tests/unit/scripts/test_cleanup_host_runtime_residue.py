"""Tests for scripts.maintenance.cleanup_host_runtime_residue helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from scripts.maintenance import cleanup_host_runtime_residue
from tests._toml import write_toml_mapping_text_file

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


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'cleanup_host_runtime_residue.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'apply = true',
                'strict = false',
                'max_heartbeat_age_seconds = 120',
                'force = false',
                'report_path = "var/artifacts/autonomy/custom/cleanup_runtime_residue.json"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_CLEANUP_HOST_RUNTIME_RESIDUE_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(cleanup_host_runtime_residue)
    try:
        assert reloaded._DEFAULTS.apply is True  # noqa: SLF001
        assert reloaded._DEFAULTS.strict is False  # noqa: SLF001
        assert reloaded._DEFAULTS.max_heartbeat_age_seconds == 120  # noqa: SLF001
        assert reloaded._DEFAULTS.force is False  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == (  # noqa: SLF001
            'var/artifacts/autonomy/custom/cleanup_runtime_residue.json'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_CLEANUP_HOST_RUNTIME_RESIDUE_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
