"""Tests for scripts.run.run_mcp_smoke."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_mcp_smoke

# ============================================================================
# Tests
# ============================================================================


def test_normalize_remainder_drops_run_and_separator():
    assert run_mcp_smoke._normalize_remainder(['run', '--', '--use-ai-config']) == [  # noqa: SLF001
        '--use-ai-config'
    ]


def test_build_command_targets_canonical_mcp_smoke_module():
    command = run_mcp_smoke._build_command(['--servers', 'openspec'])  # noqa: SLF001
    assert command == [
        run_mcp_smoke.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--servers',
        'openspec',
    ]


def test_run_applies_repo_pythonpath_before_subprocess(monkeypatch):
    captured = {}

    def _fake_apply_pythonpath(*, root):  # noqa: ANN001
        captured['root'] = root
        return {'PYTHONPATH': 'repo'}

    def _fake_run_command(command, *, cwd, env, check):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        captured['check'] = check
        return type('Result', (), {'returncode': 0})()

    monkeypatch.setattr(run_mcp_smoke, 'apply_pythonpath', _fake_apply_pythonpath)
    monkeypatch.setattr(run_mcp_smoke, 'run_command', _fake_run_command)

    exit_code = run_mcp_smoke._run(['--use-ai-config', '--servers', 'openspec'])  # noqa: SLF001

    assert exit_code == 0
    assert captured['root'] == run_mcp_smoke.SCRIPT_ROOT
    assert captured['cwd'] == run_mcp_smoke.SCRIPT_ROOT
    assert captured['env'] == {'PYTHONPATH': 'repo'}
    assert captured['check'] is False
    assert captured['command'] == [
        run_mcp_smoke.sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'smoke',
        '--use-ai-config',
        '--servers',
        'openspec',
    ]
