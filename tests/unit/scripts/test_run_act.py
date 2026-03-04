"""Tests for scripts.run.run_act."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.run import run_act

# ============================================================================
# Tests
# ============================================================================


def test_build_command_includes_defaults(tmp_path):
    args = SimpleNamespace(
        event='push',
        workflow='.github/workflows/ci.yml',
        job='',
        dry_run=False,
        verbose=False,
        actor='',
        pull=False,
        platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
        extra_args=[],
    )
    command = run_act._build_command(  # noqa: SLF001
        executable='act',
        root=tmp_path,
        args=args,
    )
    assert command[0] == 'act'
    assert command[1] == 'push'
    assert '-W' in command


def test_run_returns_127_when_act_missing(monkeypatch):
    monkeypatch.setattr(run_act, 'find_executable', lambda _name: None)
    code = run_act._run(  # noqa: SLF001
        SimpleNamespace(
            event='push',
            workflow='.github/workflows/ci.yml',
            job='',
            dry_run=False,
            verbose=False,
            actor='',
            pull=False,
            platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            extra_args=[],
        )
    )
    assert code == 127


def test_run_executes_with_resolved_act(monkeypatch, tmp_path):
    captured = {}
    monkeypatch.setattr(run_act, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_act, 'find_executable', lambda _name: '/usr/bin/act')

    def _fake_run(command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return SimpleNamespace(returncode=3)

    monkeypatch.setattr(run_act, 'run_command', _fake_run)
    code = run_act._run(  # noqa: SLF001
        SimpleNamespace(
            event='workflow_dispatch',
            workflow='.github/workflows/ci.yml',
            job='policy',
            dry_run=True,
            verbose=True,
            actor='bot',
            pull=True,
            platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            extra_args=['--container-architecture', 'linux/amd64'],
        )
    )
    assert code == 3
    assert captured['command'][0] == '/usr/bin/act'
    assert '-j' in captured['command']
