"""Tests for scripts.run.run_mcp_smoke."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_mcp_smoke as module

# ============================================================================
# Tests
# ============================================================================


def test_build_command_translates_diff_scope_to_generic_servers(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            '.config/tooling/mcp/runtime.toml',
            'scripts/run/run_youtrack_admin_recovery.py',
            'openspec/changes/demo/proposal.md',
        ],
    )

    command = module._build_command(  # noqa: SLF001
        [
            '--mcp-config',
            '.ai/mcp/mcp.json',
            '--ensure-venv',
            '--required-services-from-diff',
            '--base',
            'BASE',
            '--head',
            'HEAD',
        ]
    )

    assert '--required-services-from-diff' not in command
    assert '--base' not in command
    assert '--head' not in command
    assert command[-2:] == [
        '--servers',
        'di-effect-agents,di-effect-runbook,di-effect-ssot,openspec',
    ]


def test_run_skips_when_diff_does_not_require_any_services(
    monkeypatch,
    tmp_path: Path,
    capsys,
):
    monkeypatch.setattr(module, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: ['README.md'],
    )
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('run_command called')),
    )

    assert module._run(['--required-services-from-diff']) == 0  # noqa: SLF001
    captured = capsys.readouterr()
    assert captured.out.strip() == 'No MCP services required by diff; skipping smoke.'


def test_run_skips_unconfigured_youtrack_diff_in_ci(
    monkeypatch,
    tmp_path: Path,
    capsys,
):
    monkeypatch.setattr(module, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **_kwargs: [
            'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime_probe.py'
        ],
    )
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('run_command called')),
    )
    monkeypatch.setenv('CI', '1')
    monkeypatch.delenv('YOUTRACK_MCP_URL', raising=False)
    monkeypatch.delenv('YOUTRACK_MCP_AUTH_HEADER', raising=False)

    assert module._run(['--required-services-from-diff']) == 0  # noqa: SLF001
    captured = capsys.readouterr()
    assert captured.out.strip() == 'No MCP services required by diff; skipping smoke.'
