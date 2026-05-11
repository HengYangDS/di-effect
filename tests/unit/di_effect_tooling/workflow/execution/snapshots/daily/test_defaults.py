"""Tests for daily snapshot defaults."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.workflow.execution.snapshots.daily.defaults as defaults
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_can_load_profile_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    profile_path = tmp_path / 'daily_snapshots.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'include_work_tracking_sync = true',
                'env_file = ".config/env/tools/.env.tools.local"',
                'artifacts_dir = "var/artifacts/custom_golden_path"',
                'evidence_tag = "daily"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_DAILY_SNAPSHOTS_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(defaults)
    try:
        assert reloaded.DEFAULTS.include_work_tracking_sync is True
        assert reloaded.DEFAULTS.env_file == '.config/env/tools/.env.tools.local'
        assert reloaded.DEFAULTS.artifacts_dir == 'var/artifacts/custom_golden_path'
        assert reloaded.DEFAULTS.evidence_tag == 'daily'
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_DAILY_SNAPSHOTS_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
