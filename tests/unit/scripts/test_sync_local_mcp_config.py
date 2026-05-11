"""Tests for scripts.sync.sync_local_mcp_config."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import cast

import pytest

from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from scripts.sync import sync_local_mcp_config
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file


def _expected_npx_command() -> str:
    return 'npx.cmd' if os.name == 'nt' else 'npx'


def _mcp_servers(payload: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    return cast(Dict[str, Dict[str, object]], payload['mcpServers'])


def _server_args(server: Dict[str, object]) -> List[str]:
    return cast(List[str], server['args'])


def _server_env(server: Dict[str, object]) -> Dict[str, str]:
    return cast(Dict[str, str], server['env'])


# ============================================================================
# Tests
# ============================================================================


def test_resolve_repo_path_uses_repo_root_for_relative_targets(tmp_path: Path):
    resolved = sync_local_mcp_config.resolve_repo_path(tmp_path, '.ai/mcp/mcp.json')
    assert resolved == (tmp_path / '.ai' / 'mcp' / 'mcp.json').resolve()


def test_run_writes_repo_local_mcp_config(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload: Dict[str, object] = {'mcpServers': {'di-effect-ssot': {'command': 'python'}}}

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


def test_write_text_atomically_preserves_existing_target_on_failure(
    tmp_path: Path, monkeypatch
):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('old\n', encoding='utf-8')

    def _raise_on_temp_write(path: Path, content: str, **_kwargs) -> None:  # noqa: ANN001
        if path != target:
            raise OSError('boom')
        path.write_text(content, encoding='utf-8')

    monkeypatch.setattr(sync_local_mcp_config, 'write_text', _raise_on_temp_write)

    with pytest.raises(OSError, match='boom'):
        sync_local_mcp_config._write_text_atomically(target, 'new\n')  # noqa: SLF001

    assert target.read_text(encoding='utf-8') == 'old\n'
    assert list(target.parent.glob('.*.tmp')) == []


def test_sanitize_local_payload_replaces_semantic_memory_and_preserves_desktop_commander():
    payload: Dict[str, object] = {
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
    servers = _mcp_servers(sanitized)

    assert _server_args(servers['memory']) == [
        '-y',
        '@modelcontextprotocol/server-memory@2026.1.26',
    ]
    assert servers['memory']['_meta'] == {
        'description': 'Local-client fallback memory endpoint replacing semantic memory.',
        'priority': 'P1',
    }
    assert 'env' not in servers['memory']
    assert _server_args(servers['desktop-commander']) == [
        '-y',
        '@wonderwhy-er/desktop-commander@0.2.37',
    ]
    original_servers = _mcp_servers(payload)
    assert 'desktop-commander' in original_servers
    assert _server_args(original_servers['memory']) == ['-y', 'mcp-ai-memory@2.0.1']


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
    payload: Dict[str, object] = {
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
    servers = _mcp_servers(sanitized)

    assert servers['filesystem']['command'] == _expected_npx_command()
    assert _server_args(servers['filesystem'])[-1] == '.'
    assert _server_env(servers['github'])['GITHUB_PERSONAL_ACCESS_TOKEN'] == '__SET_ME__'
    assert _server_env(servers['context7'])['CONTEXT7_API_KEY'] == '__SET_ME__'
    assert _server_env(servers['memory-local'])['MEMORY_DB_PATH'] == (
        'var/tools/mcp/memory/memory.db'
    )
    assert _server_env(servers['memory-local'])['DATABASE_URL'] == (
        'sqlite:///var/tools/mcp/memory/memory.db'
    )
    assert _server_env(servers['local-skills'])['SKILLS_DIR'] == 'skills'
    assert 'env' not in servers['youtrack']
    assert _server_args(servers['docs-mcp-server'])[-1] == 'var/tools/mcp/docs'
    assert servers['di-effect-ssot']['command'] == 'var/venvs/mcp/Scripts/python.exe'
    assert _server_args(servers['di-effect-ssot'])[-1] == '.'
    assert _server_env(servers['di-effect-ssot'])['PYTHONPATH'] == (
        '.;packages/di-effect-tooling/src;C:/external/site-packages'
    )


def test_run_check_passes_when_repo_local_mcp_config_matches(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload: Dict[str, object] = {'mcpServers': {'di-effect-ssot': {'command': 'python'}}}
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
    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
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
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_URL', 'http://youtrack.example.test')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_TOKEN', 'token')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_PROJECT', 'PRJ')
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


def test_resolve_effective_profile_escalates_for_explicit_youtrack_mcp_in_ci(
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
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_URL', 'http://youtrack.example.test')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_TOKEN', 'token')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_PROJECT', 'PRJ')
    monkeypatch.setenv('YOUTRACK_MCP_URL', 'http://youtrack.example.test/mcp')
    monkeypatch.setenv('YOUTRACK_MCP_AUTH_HEADER', 'Bearer token')

    profile = sync_local_mcp_config._resolve_effective_profile(  # noqa: SLF001
        root=tmp_path,
        args=SimpleNamespace(
            profile='agentic-memory',
            required_services_from_diff=True,
            base='BASE',
            head='HEAD',
        ),
    )

    assert profile == 'agentic-team'


def test_run_uses_diff_aware_profile_when_requested(tmp_path: Path, monkeypatch):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload: Dict[str, object] = {'mcpServers': {'youtrack': {'command': 'npx'}}}
    render_calls: List[str] = []

    def _render_payload(**kwargs: object) -> Dict[str, object]:
        render_calls.append(cast(str, kwargs['profile']))
        return payload

    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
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
        _render_payload,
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


def test_run_keeps_current_profile_for_unconfigured_youtrack_in_ci(
    tmp_path: Path,
    monkeypatch,
):
    target = tmp_path / '.ai' / 'mcp' / 'mcp.json'
    payload: Dict[str, object] = {'mcpServers': {'di-effect-ssot': {'command': 'python'}}}
    render_calls: List[str] = []

    def _render_payload(**kwargs: object) -> Dict[str, object]:
        render_calls.append(cast(str, kwargs['profile']))
        return payload

    monkeypatch.setenv('CI', '1')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_URL', 'http://youtrack.example.test')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_TOKEN', 'token')
    monkeypatch.setenv('DI_EFFECT_YOUTRACK_PROJECT', 'PRJ')
    monkeypatch.delenv('YOUTRACK_MCP_URL', raising=False)
    monkeypatch.delenv('YOUTRACK_MCP_AUTH_HEADER', raising=False)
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
        _render_payload,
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
    assert render_calls == [sync_local_mcp_config.DEFAULT_PROFILE]
    assert load_json_mapping_file(target) == payload
