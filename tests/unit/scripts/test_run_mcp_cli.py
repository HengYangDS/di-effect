"""Tests for scripts.run.run_mcp_cli."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_mcp_cli as module

# ============================================================================
# Tests
# ============================================================================


def test_build_command_forwards_mcp_args():
    command = module._build_command(['doctor', '--profile', 'agentic-memory'])  # noqa: SLF001

    assert command == [
        module.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'doctor',
        '--profile',
        'agentic-memory',
    ]



def test_build_command_drops_optional_run_separator():
    command = module._build_command(['run', '--', 'install', '--clients', 'ai'])  # noqa: SLF001

    assert command == [
        module.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'install',
        '--clients',
        'ai',
    ]



def test_run_uses_repo_pythonpath(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'SCRIPT_ROOT', tmp_path)
    seen = {}

    def _fake_run(command, **kwargs):  # noqa: ANN001
        seen['command'] = list(command)
        seen['cwd'] = kwargs['cwd']
        seen['env'] = dict(kwargs['env'])
        seen['check'] = kwargs['check']
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', _fake_run)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': str(root)})

    assert module._run(['install', '--clients', 'junie']) == 0  # noqa: SLF001
    assert seen['command'] == [
        module.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'install',
        '--clients',
        'junie',
    ]
    assert seen['cwd'] == tmp_path
    assert seen['env'] == {'PYTHONPATH': str(tmp_path)}
    assert seen['check'] is False
