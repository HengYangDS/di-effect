"""Tests for scripts.run.run_openspec_full_chain_drill."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.run import run_openspec_full_chain_drill as module

# ============================================================================
# Helpers
# ============================================================================


class _Result:
    def __init__(self, returncode: int = 0, stdout: str = '', stderr: str = '') -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


# ============================================================================
# Tests
# ============================================================================


def test_run_writes_reports_when_steps_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'spec_bridge_status',
        lambda: {'repo_root': tmp_path.as_posix(), 'executables': {'openspec': True}},
    )

    def fake_run_command(command, cwd, capture_output, check, timeout):
        if 'smoke' in command:
            return _Result(returncode=0, stdout='[{"name":"openspec","ok":true}]', stderr='')
        return _Result(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    for rel in [
        'AGENTS.md',
        'rules/agents/agents.md',
        'skills/README.md',
        'docs/_meta/agent_manifest.json',
        'openspec/changes/README.md',
        'tools/mcp/README.md',
    ]:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x', encoding='utf-8')

    args = SimpleNamespace(
        output_json='var/artifacts/openspec/full_chain_drill.test.json',
        output_markdown='var/artifacts/openspec/full_chain_drill.test.md',
        timeout_seconds=30,
        continue_on_failure=True,
    )

    exit_code = module._run(args)  # noqa: SLF001

    payload = json.loads((tmp_path / args.output_json).read_text(encoding='utf-8'))
    rendered = (tmp_path / args.output_markdown).read_text(encoding='utf-8')

    assert exit_code == 0
    assert payload['summary']['status'] == 'pass'
    assert payload['summary']['required_failures'] == 0
    assert payload['activation_contract']['ok'] is True
    assert (tmp_path / payload['artifacts']['mcp_smoke_json']).is_file()
    assert (tmp_path / payload['artifacts']['runtime_contract_json']).is_file()
    assert 'OpenSpec Full-Chain Drill' in rendered
    assert '## Steps' in rendered
    assert 'MCP smoke JSON' in rendered


def test_run_returns_blocked_when_required_step_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'spec_bridge_status',
        lambda: {'repo_root': tmp_path.as_posix(), 'executables': {'openspec': False}},
    )

    calls = {'count': 0}

    def fake_run_command(command, cwd, capture_output, check, timeout):
        calls['count'] += 1
        if calls['count'] == 1:
            return _Result(returncode=1, stdout='', stderr='boom')
        return _Result(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'run_command', fake_run_command)

    for rel in [
        'AGENTS.md',
        'rules/agents/agents.md',
        'skills/README.md',
        'docs/_meta/agent_manifest.json',
        'openspec/changes/README.md',
        'tools/mcp/README.md',
    ]:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x', encoding='utf-8')

    args = SimpleNamespace(
        output_json='var/artifacts/openspec/full_chain_drill.test.json',
        output_markdown='var/artifacts/openspec/full_chain_drill.test.md',
        timeout_seconds=30,
        continue_on_failure=False,
    )

    exit_code = module._run(args)  # noqa: SLF001

    payload = json.loads((tmp_path / args.output_json).read_text(encoding='utf-8'))
    assert exit_code == 1
    assert payload['summary']['status'] == 'blocked'
    assert payload['summary']['required_failures'] == 1
