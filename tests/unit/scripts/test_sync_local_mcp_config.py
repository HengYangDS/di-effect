"""Tests for scripts.sync.sync_local_mcp_config."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.sync import sync_local_mcp_config

# ============================================================================
# Tests
# ============================================================================


def test_resolve_target_path_uses_repo_root_for_relative_targets(tmp_path: Path):
    resolved = sync_local_mcp_config._resolve_target_path(  # noqa: SLF001
        tmp_path,
        '.ai/mcp/mcp.json',
    )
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
            profile='agentic-memory',
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=False,
            shared_config=None,
            skip_shared=False,
        )
    )

    assert code == 0
    assert json.loads(target.read_text(encoding='utf-8')) == payload


def test_sanitize_local_payload_replaces_semantic_memory_and_omits_desktop_commander():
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
    assert 'desktop-commander' not in sanitized['mcpServers']
    assert 'desktop-commander' in payload['mcpServers']
    assert payload['mcpServers']['memory']['args'] == ['-y', 'mcp-ai-memory@2.0.1']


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
            profile='agentic-memory',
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
    target.write_text('{}\n', encoding='utf-8')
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
            profile='agentic-memory',
            python_cmd='python',
            mcp_python=None,
            ensure_venv_flag=False,
            shared_config=None,
            skip_shared=False,
        )
    )

    assert code == 1
