"""Tests for scripts.run.run_youtrack_channel_poc."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_youtrack_channel_poc as module

# ============================================================================
# Tests
# ============================================================================


def test_build_summary_reports_blocked_mode_matrix():
    summary = module._build_summary(  # noqa: SLF001
        provider='youtrack',
        profile='agentic-team',
        stage='plan',
        profile_selection={'work_tracking': 'gitlab'},
        provider_modes={
            'strict_single_master': {'allowed_in_current_mode': False},
            'adapter_mode': {'allowed_in_current_mode': True},
            'local_first': {'allowed_in_current_mode': True, 'ready': False},
        },
        verdict={'ok': False, 'blockers': ['x']},
    )
    assert summary['status'] == 'blocked'
    assert summary['blocker_count'] == 1
    assert summary['selected_work_tracking_provider'] == 'gitlab'
    assert summary['mode_status']['strict_single_master_allowed'] is False
    assert summary['mode_status']['local_first_ready'] is False


def test_build_next_actions_emits_expected_remediations():
    actions = module._build_next_actions(  # noqa: SLF001
        verdict={'ok': False, 'blockers': ['x']},
        env_status={
            'required_env': {
                'DI_EFFECT_YOUTRACK_URL': {'valid': False},
                'DI_EFFECT_YOUTRACK_TOKEN': {'valid': False},
                'DI_EFFECT_YOUTRACK_PROJECT': {'valid': True},
            }
        },
        provider_modes={'local_first': {'allowed_in_current_mode': False}},
        profile_selection={'work_tracking': 'gitlab'},
        required_servers=[],
        live={'mcp_probe': {'ok': False}, 'rest_probe': {'ok': False}},
        check_live=True,
    )
    messages = [str(item.get('action') or '') for item in actions]
    assert any('work_tracking selection' in message for message in messages)
    assert any('required YouTrack env variables' in message for message in messages)
    assert any('local-first provider mode lock policy' in message for message in messages)
    assert any('MCP_URL endpoint reachability' in message for message in messages)
    assert any('REST endpoint reachability' in message for message in messages)


def test_run_writes_report_with_schema_sections(tmp_path, monkeypatch):
    class _FakeAssembly(object):
        def canonical_profile(self, value):
            return str(value)

        def profile_provider_selection(self, _profile):
            return {'work_tracking': 'youtrack'}

        def resolve_gate_required_servers(self, **_kwargs):
            return ['youtrack']

    def _fake_lock_status(provider, *, allow_adapter_mode, enforce_single_master, environ):
        _ = enforce_single_master
        _ = environ
        if provider != 'youtrack':
            return {
                'provider': provider,
                'single_master_provider': 'gitlab',
                'adapter_only': provider == 'youtrack',
                'authoritative_provider': False,
                'ready': True,
                'allowed_in_current_mode': False,
                'control_plane_locked': False,
                'missing_env': [],
                'violations': [
                    'provider must match single-master authority: expected=gitlab got=control_plane'
                ],
            }
        return {
            'provider': 'youtrack',
            'single_master_provider': 'gitlab',
            'adapter_only': True,
            'authoritative_provider': False,
            'ready': True,
            'allowed_in_current_mode': bool(allow_adapter_mode),
            'control_plane_locked': False,
            'missing_env': [],
            'violations': []
            if allow_adapter_mode
            else ['provider=youtrack is adapter-only; enable adapter mode explicitly'],
        }

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'load_mcp_assembly', lambda root: _FakeAssembly())
    monkeypatch.setattr(module, 'resolve_control_plane_lock_status', _fake_lock_status)

    args = SimpleNamespace(
        profile='agentic-team',
        stage='plan',
        provider='youtrack',
        env_file='.config/env/tools/.env.tools.local',
        no_env_file=True,
        check_live=False,
        timeout_seconds=3,
        output_json='var/artifacts/work_tracking/youtrack_channel_poc.json',
    )
    exit_code = module._run(args)  # noqa: SLF001

    output = tmp_path / Path(args.output_json)
    assert exit_code == 0
    assert output.is_file()
    payload = json.loads(output.read_text(encoding='utf-8'))
    assert payload['schema_version'] == module.REPORT_SCHEMA_VERSION
    assert isinstance(payload['env_overlay'], dict)
    assert isinstance(payload['env_status']['canonical_youtrack'], dict)
    assert isinstance(payload['summary'], dict)
    assert isinstance(payload['diagnostics'], dict)
    assert isinstance(payload['next_actions'], list)


def test_resolve_env_overlay_applies_youtrack_token_and_url_fallback(tmp_path, monkeypatch):
    env_file = tmp_path / '.env.test'
    env_file.write_text(
        '\n'.join(
            [
                'DI_EFFECT_YOUTRACK_TOKEN=__SET_ME__',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer token-from-header',
                'YOUTRACK_MCP_URL=http://localhost:8080/mcp',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_URL', 'http://host.docker.internal:8081')
    args = SimpleNamespace(
        env_file='.env.test',
        no_env_file=False,
        use_mcp_auth_token_fallback=True,
    )

    env, overlay = module._resolve_env_overlay(root=tmp_path, args=args)  # noqa: SLF001

    assert env['DI_EFFECT_YOUTRACK_TOKEN'] == 'token-from-header'
    assert env['DI_EFFECT_YOUTRACK_URL'] == 'http://localhost:8080'
    assert overlay['token_fallback_applied'] is True
    assert overlay['url_fallback_applied'] is True


def test_run_live_probes_use_canonical_youtrack_config(monkeypatch):
    calls = []

    def _fake_probe_url(*, url, headers, timeout_seconds):  # noqa: ANN001
        calls.append(
            {
                'url': url,
                'headers': dict(headers),
                'timeout_seconds': timeout_seconds,
            }
        )
        return {'ok': True, 'status': 200}

    monkeypatch.setattr(module, '_probe_url', _fake_probe_url)
    config = module.resolve_youtrack_env_config(
        {
            'DI_EFFECT_YOUTRACK_URL': 'http://localhost:8081',
            'DI_EFFECT_YOUTRACK_PORT': '8080',
            'DI_EFFECT_YOUTRACK_TOKEN': 'token',
            'DI_EFFECT_YOUTRACK_PROJECT': 'PRJ',
            'YOUTRACK_MCP_URL': 'http://localhost:8081/mcp',
            'YOUTRACK_MCP_AUTH_HEADER': '__SET_ME__',
        }
    )

    payload = module._run_live_probes(  # noqa: SLF001
        youtrack_config=config,
        timeout_seconds=3,
        check_live=True,
    )

    assert payload['enabled'] is True
    assert calls[0]['url'] == 'http://localhost:8080/mcp'
    assert calls[0]['headers']['Authorization'] == 'Bearer token'
    assert calls[1]['url'].startswith('http://localhost:8080/api/admin/projects')
    assert calls[1]['headers']['Authorization'] == 'Bearer token'
