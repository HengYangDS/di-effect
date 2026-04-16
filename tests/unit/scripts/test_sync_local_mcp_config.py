"""Tests for scripts.sync.sync_local_mcp_config."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from scripts.sync import sync_local_mcp_config
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file


def _expected_npx_command() -> str:
    return 'npx.cmd' if os.name == 'nt' else 'npx'


# ============================================================================
# Tests
# ============================================================================


def test_resolve_repo_path_uses_repo_root_for_relative_targets(tmp_path: Path):
    resolved = sync_local_mcp_config.resolve_repo_path(tmp_path, '.ai/mcp/mcp.json')
    assert resolved == (tmp_path / '.ai' / 'mcp' / 'mcp.json').resolve()


def test_run_writes_repo_local_mcp_config(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload = {'mcpServers': {'di-effect-ssot': {'command': 'python'}}}

    monkeypatch.setattr(sync_local_mcp_config, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_local_mcp_config,
        '_render_local_payload',
        lambda **_kwargs: payload,
    )

    code = sync_local_mcp_config._run(  # noqa: SLF001
        SimpleNamespace(
            check=False,
            target='.ai/mcp/mcp.json',
            profile=sync_local_mcp_config.DEFAULT_PROFILE,
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=False,
            shared_config=None,
            skip_shared=False,
        )
    )

    assert code == 0
    assert load_json_mapping_file(target) == payload


def test_sanitize_local_payload_replaces_semantic_memory_and_preserves_desktop_commander():
    payload = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', 'mcp-ai-memory@2.0.1'],
                'env': {'DATABASE_URL': 'sqlite:///var/tools/mcp/memory/memory.db'},
                '_meta': {'description': 'Semantic memory', 'priority': 'P1'},
            },
            'memory-lite': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
                '_meta': {'description': 'Fallback memory', 'priority': 'P2'},
            },
            'desktop-commander': {
                'command': 'npx',
                'args': ['-y', '@wonderwhy-er/desktop-commander@0.2.37'],
            },
            'filesystem': {'command': 'npx'},
        }
    }

    sanitized = sync_local_mcp_config._sanitize_local_payload(payload)  # noqa: SLF001

    assert sanitized['mcpServers']['memory']['args'] == [
        '-y',
        '@modelcontextprotocol/server-memory@2026.1.26',
    ]
    assert sanitized['mcpServers']['memory']['_meta'] == {
        'description': 'Local-client fallback memory endpoint replacing semantic memory.',
        'priority': 'P1',
    }
    assert 'env' not in sanitized['mcpServers']['memory']
    assert sanitized['mcpServers']['desktop-commander']['args'] == [
        '-y',
        '@wonderwhy-er/desktop-commander@0.2.37',
    ]
    assert 'desktop-commander' in payload['mcpServers']
    assert payload['mcpServers']['memory']['args'] == ['-y', 'mcp-ai-memory@2.0.1']


def test_sanitize_local_payload_normalizes_repo_paths_and_redacts_env(tmp_path: Path):
    repo_root = tmp_path.resolve()
    repo_root_str = repo_root.as_posix()
    env_path = repo_root / TOOLS_ENV_EXAMPLE_REL_PATH
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(
        '\n'.join(
            (
                'SKILLS_DIR=skills',
                'MEMORY_DB_PATH=var/tools/mcp/memory/memory.db',
                'DATABASE_URL=sqlite:///var/tools/mcp/memory/memory.db',
                'CONTEXT7_API_KEY=__SET_ME__',
                'GITHUB_PERSONAL_ACCESS_TOKEN=__SET_ME__',
                'YOUTRACK_MCP_URL=http://localhost:8081/mcp',
                'YOUTRACK_MCP_AUTH_HEADER=Bearer __SET_ME__',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    pythonpath = ';'.join(
        (
            repo_root_str,
            f'{repo_root_str}/packages/di-effect-tooling/src',
            'C:/external/site-packages',
        )
    )
    payload = {
        'mcpServers': {
            'filesystem': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-filesystem@2026.1.14', repo_root_str],
            },
            'github': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-github@2025.4.8'],
                'env': {'GITHUB_PERSONAL_ACCESS_TOKEN': 'ghp_secret'},
            },
            'context7': {
                'command': 'npx',
                'args': ['-y', '@upstash/context7-mcp@2.1.2'],
                'env': {'CONTEXT7_API_KEY': 'ctx-secret'},
            },
            'memory-local': {
                'command': 'npx',
                'args': ['-y', '@j0hanz/memory-mcp@1.7.0'],
                'env': {
                    'MEMORY_DB_PATH': f'{repo_root_str}/var/tools/mcp/memory/memory.db',
                    'DATABASE_URL': f'sqlite:///{repo_root_str}/var/tools/mcp/memory/memory.db',
                },
            },
            'local-skills': {
                'command': 'npx',
                'args': ['-y', 'local-skills-mcp@0.4.4'],
                'env': {'SKILLS_DIR': f'{repo_root_str}/skills'},
            },
            'youtrack': {
                'command': 'npx',
                'args': [
                    '-y',
                    'mcp-remote@0.1.38',
                    'http://localhost:8080/mcp',
                    '--header',
                    'Authorization:Bearer local-secret',
                ],
            },
            'docs-mcp-server': {
                'command': 'npx',
                'args': [
                    '-y',
                    '@arabold/docs-mcp-server@2.0.4',
                    'mcp',
                    '--protocol',
                    'stdio',
                    '--read-only',
                    '--store-path',
                    f'{repo_root_str}/var/tools/mcp/docs',
                ],
            },
            'di-effect-ssot': {
                'command': f'{repo_root_str}/var/venvs/mcp/Scripts/python.exe',
                'args': [
                    '-u',
                    '-m',
                    'di_effect_tooling.mcp.servers.ssot',
                    '--root',
                    repo_root_str,
                ],
                'env': {'PYTHONPATH': pythonpath},
            },
        }
    }

    sanitized = sync_local_mcp_config._sanitize_local_payload(  # noqa: SLF001
        payload,
        root=repo_root,
    )

    assert sanitized['mcpServers']['filesystem']['command'] == _expected_npx_command()
    assert sanitized['mcpServers']['filesystem']['args'][-1] == '.'
    assert sanitized['mcpServers']['github']['env']['GITHUB_PERSONAL_ACCESS_TOKEN'] == '__SET_ME__'
    assert sanitized['mcpServers']['context7']['env']['CONTEXT7_API_KEY'] == '__SET_ME__'
    assert sanitized['mcpServers']['memory-local']['env']['MEMORY_DB_PATH'] == (
        'var/tools/mcp/memory/memory.db'
    )
    assert sanitized['mcpServers']['memory-local']['env']['DATABASE_URL'] == (
        'sqlite:///var/tools/mcp/memory/memory.db'
    )
    assert sanitized['mcpServers']['local-skills']['env']['SKILLS_DIR'] == 'skills'
    assert 'env' not in sanitized['mcpServers']['youtrack']
    assert sanitized['mcpServers']['docs-mcp-server']['args'][-1] == 'var/tools/mcp/docs'
    assert (
        sanitized['mcpServers']['di-effect-ssot']['command'] == 'var/venvs/mcp/Scripts/python.exe'
    )
    assert sanitized['mcpServers']['di-effect-ssot']['args'][-1] == '.'
    assert sanitized['mcpServers']['di-effect-ssot']['env']['PYTHONPATH'] == (
        '.;packages/di-effect-tooling/src;C:/external/site-packages'
    )


def test_run_check_passes_when_repo_local_mcp_config_matches(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload = {'mcpServers': {'di-effect-ssot': {'command': 'python'}}}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(sync_local_mcp_config._serialize_payload(payload), encoding='utf-8')  # noqa: SLF001

    monkeypatch.setattr(sync_local_mcp_config, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_local_mcp_config,
        '_render_local_payload',
        lambda **_kwargs: payload,
    )

    code = sync_local_mcp_config._run(  # noqa: SLF001
        SimpleNamespace(
            check=True,
            target='.ai/mcp/mcp.json',
            profile=sync_local_mcp_config.DEFAULT_PROFILE,
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=False,
            shared_config=None,
            skip_shared=False,
        )
    )

    assert code == 0


def test_run_check_detects_repo_local_mcp_drift(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(target, {}, indent=None)
    payload = {'mcpServers': {'di-effect-ssot': {'command': 'python'}}}

    monkeypatch.setattr(sync_local_mcp_config, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_local_mcp_config,
        '_render_local_payload',
        lambda **_kwargs: payload,
    )

    code = sync_local_mcp_config._run(  # noqa: SLF001
        SimpleNamespace(
            check=True,
            target='.ai/mcp/mcp.json',
            profile=sync_local_mcp_config.DEFAULT_PROFILE,
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=False,
            shared_config=None,
            skip_shared=False,
        )
    )

    assert code == 1


def test_resolve_effective_profile_escalates_for_youtrack_diff(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        sync_local_mcp_config,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )

    profile = sync_local_mcp_config._resolve_effective_profile(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            profile=sync_local_mcp_config.DEFAULT_PROFILE,
            required_services_from_diff=True,
            base='BASE',
            head='HEAD',
        ),
    )

    assert profile == 'agentic-team'


def test_resolve_effective_profile_keeps_current_profile_without_sensitive_diff(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setattr(
        sync_local_mcp_config,
        'git_changed_files',
        lambda *_args, **_kwargs: ['README.md'],
    )

    profile = sync_local_mcp_config._resolve_effective_profile(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            profile='agentic-memory',
            required_services_from_diff=True,
            base='BASE',
            head='HEAD',
        ),
    )

    assert profile == 'agentic-memory'


def test_resolve_effective_profile_keeps_current_profile_for_unconfigured_youtrack_in_ci(
    monkeypatch,
    tmp_path: Path,
):
    monkeypatch.setattr(
        sync_local_mcp_config,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setenv('CI', '1')
    monkeypatch.delenv('YOUTRACK_MCP_URL', raising=False)
    monkeypatch.delenv('YOUTRACK_MCP_AUTH_HEADER', raising=False)

    profile = sync_local_mcp_config._resolve_effective_profile(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            profile='agentic-memory',
            required_services_from_diff=True,
            base='BASE',
            head='HEAD',
        ),
    )

    assert profile == 'agentic-memory'


def test_run_uses_diff_aware_profile_when_requested(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload = {'mcpServers': {'youtrack': {'command': 'npx'}}}
    render_calls = []

    monkeypatch.setattr(sync_local_mcp_config, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        sync_local_mcp_config,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setattr(
        sync_local_mcp_config,
        '_render_local_payload',
        lambda **kwargs: render_calls.append(kwargs['profile']) or payload,
    )

    code = sync_local_mcp_config._run(  # noqa: SLF001
        SimpleNamespace(
            check=False,
            target='.ai/mcp/mcp.json',
            profile=sync_local_mcp_config.DEFAULT_PROFILE,
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=False,
            shared_config=None,
            skip_shared=False,
            required_services_from_diff=True,
            base='BASE',
            head='HEAD',
        )
    )

    assert code == 0
    assert render_calls == ['agentic-team']
    assert load_json_mapping_file(target) == payload
