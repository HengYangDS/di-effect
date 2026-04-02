"""Tests for di_effect_tooling.work_tracking.runtime_env."""

# ============================================================================
# Imports
# ============================================================================

import os

from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_cli_args
from di_effect_tooling.work_tracking.runtime_env import build_work_tracking_env_file_cli_args
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env
from di_effect_tooling.work_tracking.runtime_env import load_work_tracking_env_overlay
from di_effect_tooling.work_tracking.runtime_env import normalize_work_tracking_env_file_cli_value
from di_effect_tooling.work_tracking.runtime_env import temporary_env_overlay

# ============================================================================
# Tests
# ============================================================================


def test_load_work_tracking_env_overlay_applies_youtrack_fallbacks(tmp_path):
    env_file = tmp_path / '.env.tools.local'
    env_file.write_text(
        '\n'.join(
            (
                'DI_EFFECT_YOUTRACK_TOKEN=__SET_ME__',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token-from-header',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    overlay, metadata = load_work_tracking_env_overlay(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
        source_env={},
    )

    assert overlay['DI_EFFECT_YOUTRACK_TOKEN'] == 'token-from-header'
    assert overlay['DI_EFFECT_YOUTRACK_URL'] == 'http://localhost:8080'
    assert metadata == {
        'token_fallback_applied': True,
        'url_fallback_applied': True,
    }


def test_load_work_tracking_env_overlay_ignores_process_direct_youtrack_values_for_mcp_fallback(
    tmp_path,
):
    env_file = tmp_path / '.env.tools.local'
    env_file.write_text('DI_EFFECT_YOUTRACK_TOKEN=__SET_ME__\n', encoding='utf-8')

    overlay, metadata = load_work_tracking_env_overlay(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
        source_env={
            'DI_EFFECT_YOUTRACK_TOKEN': 'process-token',
            'DI_EFFECT_YOUTRACK_URL': 'http://process-host:9999',
            'YOUTRACK_MCP_AUTH_HEADER': 'Bearer token-from-header',
            'YOUTRACK_MCP_URL': 'http://localhost:8080/mcp',
        },
    )

    assert overlay['DI_EFFECT_YOUTRACK_TOKEN'] == 'token-from-header'
    assert overlay['DI_EFFECT_YOUTRACK_URL'] == 'http://localhost:8080'
    assert metadata == {
        'token_fallback_applied': True,
        'url_fallback_applied': True,
    }


def test_load_work_tracking_env_merges_process_env_and_overlay(tmp_path):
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


def test_load_work_tracking_env_overlay_fallback_overrides_process_youtrack_url(tmp_path):
    env_file = tmp_path / '.env.tools.local'
    env_file.write_text(
        '\n'.join(
            (
                'DI_EFFECT_YOUTRACK_TOKEN=__SET_ME__',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token-from-header',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    env, metadata = load_work_tracking_env(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
        source_env={
            'DI_EFFECT_YOUTRACK_URL': 'http://host.docker.internal:8081',
            'DI_EFFECT_YOUTRACK_TOKEN': '__SET_ME__',
        },
    )

    assert env['DI_EFFECT_YOUTRACK_TOKEN'] == 'token-from-header'
    assert env['DI_EFFECT_YOUTRACK_URL'] == 'http://localhost:8080'
    assert metadata == {
        'token_fallback_applied': True,
        'url_fallback_applied': True,
    }


def test_load_work_tracking_env_overlay_canonicalizes_local_youtrack_port(tmp_path):
    env_file = tmp_path / '.env.tools.local'
    env_file.write_text(
        '\n'.join(
            (
                'DI_EFFECT_YOUTRACK_PORT=8080',
                'DI_EFFECT_YOUTRACK_URL=http://localhost:8081',
                'YOUTRACK_MCP_URL=http://localhost:8081/mcp',
                'DI_EFFECT_YOUTRACK_TOKEN=local-token',
                'YOUTRACK_MCP_AUTH_HEADER=__SET_ME__',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    overlay, metadata = load_work_tracking_env_overlay(
        root=tmp_path,
        env_file='.env.tools.local',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
        source_env={},
    )

    assert overlay['DI_EFFECT_YOUTRACK_URL'] == 'http://localhost:8080'
    assert overlay['YOUTRACK_MCP_URL'] == 'http://localhost:8080/mcp'
    assert overlay['YOUTRACK_MCP_AUTH_HEADER'] == 'Bearer local-token'
    assert metadata == {
        'token_fallback_applied': False,
        'url_fallback_applied': False,
    }


def test_load_work_tracking_env_overlay_falls_back_to_tools_example_when_local_missing(tmp_path):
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


def test_temporary_env_overlay_restores_previous_values(monkeypatch):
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


def test_build_work_tracking_env_file_cli_args_supports_local_and_process_modes():
    assert build_work_tracking_env_file_cli_args(
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=False,
    ) == ['--env-file', '.config/env/tools/.env.tools.local']
    assert build_work_tracking_env_file_cli_args(
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
    ) == ['--no-env-file']


def test_normalize_work_tracking_env_file_cli_value_falls_back_to_canonical_default():
    assert normalize_work_tracking_env_file_cli_value('') == '.config/env/tools/.env.tools.local'
    assert normalize_work_tracking_env_file_cli_value(None) == '.config/env/tools/.env.tools.local'
    assert normalize_work_tracking_env_file_cli_value(' .env.custom ') == '.env.custom'


def test_build_work_tracking_env_cli_args_appends_fallback_flag():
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
