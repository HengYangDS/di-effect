"""Tests for OpenSpec container smoke runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.openspec.runtime.container as module
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Result:
    returncode: int = 0
    stdout: str = ''
    stderr: str = ''


# ============================================================================
# Tests
# ============================================================================


def test_run_container_smoke_includes_env_file_in_compose_args(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / '.env.tools'
    compose_file = tmp_path / 'compose.yaml'
    env_file.write_text('X=1\n', encoding='utf-8')
    compose_file.write_text('services: {}\n', encoding='utf-8')

    commands = []

    def fake_run_command(
        command: object, cwd: object, capture_output: object, check: object
    ) -> object:
        commands.append((command, cwd, capture_output, check))
        return _Result(returncode=0, stdout='ok', stderr='')

    monkeypatch.setattr(module, 'resolve_tools_env_file', lambda root: env_file)
    monkeypatch.setattr(module, 'AGENTIC_COMPOSE_REL_PATH', Path('compose.yaml'))
    monkeypatch.setattr(module.shutil, 'which', lambda name: 'docker' if name == 'docker' else None)
    monkeypatch.setattr(module, 'run_command', fake_run_command)

    report = module.run_container_smoke(tmp_path, service='openspec')

    expected_base = [
        'docker',
        'compose',
        '--env-file',
        str(env_file),
        '-f',
        str(compose_file),
    ]

    assert report['ok'] is True
    assert report['compose_file'] == 'compose.yaml'
    assert report['env_file'] == '.env.tools'
    assert commands == [
        ([*expected_base, 'up', '-d', '--build', 'openspec'], tmp_path, True, False),
        (
            [
                *expected_base,
                'exec',
                '-T',
                'openspec',
                'di-effect',
                'repo',
                'check',
                'mcp',
                'render',
                '--profile',
                'openspec',
            ],
            tmp_path,
            True,
            False,
        ),
    ]
