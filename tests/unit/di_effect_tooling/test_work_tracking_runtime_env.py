"""Tests for di_effect_tooling.work_tracking.runtime.env."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

from di_effect_tooling.work_tracking.runtime.env import build_work_tracking_env_cli_args
from di_effect_tooling.work_tracking.runtime.env import build_work_tracking_env_file_cli_args
from di_effect_tooling.work_tracking.runtime.env import load_work_tracking_env
from di_effect_tooling.work_tracking.runtime.env import load_work_tracking_env_overlay
from di_effect_tooling.work_tracking.runtime.env import normalize_work_tracking_env_file_cli_value
from di_effect_tooling.work_tracking.runtime.env import temporary_env_overlay

# ============================================================================
# Tests
# ============================================================================


def test_load_work_tracking_env_overlay_reads_env_file_without_fallbacks(tmp_path: Path) -> None:
    env_file = tmp_path / '.env.tools.local'
    env_file.write_text(
        'DI_EFFECT_GITLAB_TOKEN=overlay-token\nDATABASE_URL=sqlite:///tmp/memory.db\n',
        encoding='utf-8',
    )

    overlay, metadata = load_work_tracking_env_overlay(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
        source_env={},
    )

    assert overlay == {
        'DI_EFFECT_GITLAB_TOKEN': 'overlay-token',
        'DATABASE_URL': 'sqlite:///tmp/memory.db',
    }
    assert metadata == {
        'token_fallback_applied': False,
        'url_fallback_applied': False,
    }


def test_load_work_tracking_env_merges_process_env_and_overlay(tmp_path: Path) -> None:
    env_file = tmp_path / '.env.tools.local'
    env_file.write_text('DI_EFFECT_GITLAB_TOKEN=overlay-token\n', encoding='utf-8')

    env, metadata = load_work_tracking_env(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
        source_env={
            'DI_EFFECT_GITLAB_URL': 'https://gitlab.internal',
            'DI_EFFECT_GITLAB_TOKEN': 'process-token',
            'DI_EFFECT_GITLAB_PROJECT_ID': '42',
        },
    )

    assert env['DI_EFFECT_GITLAB_URL'] == 'https://gitlab.internal'
    assert env['DI_EFFECT_GITLAB_TOKEN'] == 'overlay-token'
    assert env['DI_EFFECT_GITLAB_PROJECT_ID'] == '42'
    assert metadata == {
        'token_fallback_applied': False,
        'url_fallback_applied': False,
    }


def test_load_work_tracking_env_overlay_returns_empty_when_no_env_file_requested(
    tmp_path: Path,
) -> None:
    overlay, metadata = load_work_tracking_env_overlay(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=True,
        use_mcp_auth_token_fallback=False,
        source_env={},
    )

    assert overlay == {}
    assert metadata == {
        'token_fallback_applied': False,
        'url_fallback_applied': False,
    }


def test_load_work_tracking_env_overlay_falls_back_to_tools_example_when_local_missing(
    tmp_path: Path,
) -> None:
    tools_env_dir = tmp_path / '.config' / 'env' / 'tools'
    tools_env_dir.mkdir(parents=True, exist_ok=True)
    (tools_env_dir / '.env.tools.example').write_text(
        'DI_EFFECT_GITLAB_TOKEN=example-token\n',
        encoding='utf-8',
    )

    overlay, metadata = load_work_tracking_env_overlay(
        root=tmp_path,
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=False,
        source_env={},
    )

    assert overlay['DI_EFFECT_GITLAB_TOKEN'] == 'example-token'
    assert metadata == {
        'token_fallback_applied': False,
        'url_fallback_applied': False,
    }


def test_temporary_env_overlay_restores_previous_values(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_TEST_EXISTING', 'before')
    monkeypatch.delenv('DI_EFFECT_TEST_NEW', raising=False)

    with temporary_env_overlay(
        {
            'DI_EFFECT_TEST_EXISTING': 'after',
            'DI_EFFECT_TEST_NEW': 'new-value',
        }
    ):
        assert os.environ['DI_EFFECT_TEST_EXISTING'] == 'after'
        assert os.environ['DI_EFFECT_TEST_NEW'] == 'new-value'

    assert os.environ['DI_EFFECT_TEST_EXISTING'] == 'before'
    assert 'DI_EFFECT_TEST_NEW' not in os.environ


def test_build_work_tracking_env_file_cli_args_supports_local_and_process_modes() -> None:
    assert build_work_tracking_env_file_cli_args(
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
    ) == ['--env-file', '.config/env/tools/.env.tools.local']
    assert build_work_tracking_env_file_cli_args(
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
    ) == ['--no-env-file']


def test_normalize_work_tracking_env_file_cli_value_falls_back_to_canonical_default() -> None:
    assert normalize_work_tracking_env_file_cli_value('') == '.config/env/tools/.env.tools.local'
    assert normalize_work_tracking_env_file_cli_value(None) == '.config/env/tools/.env.tools.local'
    assert normalize_work_tracking_env_file_cli_value(' .env.custom ') == '.env.custom'


def test_build_work_tracking_env_cli_args_appends_reserved_flag() -> None:
    assert build_work_tracking_env_cli_args(
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
    ) == [
        '--env-file',
        '.config/env/tools/.env.tools.local',
        '--use-mcp-auth-token-fallback',
    ]
    assert build_work_tracking_env_cli_args(
        env_file='',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
    ) == [
        '--env-file',
        '.config/env/tools/.env.tools.local',
        '--use-mcp-auth-token-fallback',
    ]
    assert build_work_tracking_env_cli_args(
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
        use_mcp_auth_token_fallback=False,
    ) == ['--no-env-file', '--no-mcp-auth-token-fallback']
