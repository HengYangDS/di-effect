"""Tests for the act emulation runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.emulation.act as module
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.ci.emulation.local_changed_scope import LocalChangedScopeFacts
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_build_command_includes_defaults(tmp_path: Path) -> None:
    args = TestNamespace(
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
    command = module.build_command(
        executable='act',
        root=tmp_path,
        args=args,
    )
    assert command[0] == 'act'
    assert command[1] == 'push'
    assert '-W' in command


def test_run_returns_127_when_act_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    code = module.run(
        TestNamespace(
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


def test_run_executes_with_resolved_act(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'find_executable', lambda _name: '/usr/bin/act')

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result(returncode=3)

    monkeypatch.setattr(module, 'run_command', _fake_run)
    code = module.run(
        TestNamespace(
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


def test_run_injects_local_changed_scope_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'find_executable', lambda _name: '/usr/bin/act')

    def _fake_materialize(root: object, **kwargs: object) -> object:
        captured['materialize'] = {'root': root, **kwargs}
        return LocalChangedScopeFacts(
            payload={'schema_version': 1, 'paths': ['.config/ci/emulators/act.yml']},
            payload_json='{"paths":[".config/ci/emulators/act.yml"],"schema_version":1}',
            manifest_rel='var/tmp/ci/act/governance-facts.json',
            env_bindings=(
                (
                    'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST',
                    'var/tmp/ci/act/governance-facts.json',
                ),
                ('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts'),
            ),
            cleanup_paths=(Path('var/tmp/ci/act/governance-facts.json'),),
            required_mcp_services=('openspec',),
        )

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result()

    def _fake_cleanup(*, root: Path, paths: object) -> None:
        captured['cleanup'] = {'root': root, 'paths': paths}

    monkeypatch.setattr(module, 'materialize_local_changed_scope_facts', _fake_materialize)
    monkeypatch.setattr(module, 'cleanup_local_changed_scope_files', _fake_cleanup)
    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            event='push',
            workflow='.config/ci/emulators/act.yml',
            job='ci-fast',
            dry_run=False,
            verbose=False,
            actor='',
            pull=False,
            platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            extra_args=['--container-architecture', 'linux/arm64'],
        )
    )

    assert code == 0
    assert captured['materialize'] == {
        'root': tmp_path,
        'output_path': module._LOCAL_SCOPE_MANIFEST,  # noqa: SLF001
    }
    manifest_path = tmp_path / 'var/tmp/ci/act/governance-facts.json'
    manifest_mount = f'{manifest_path.parent}:{manifest_path.parent}:ro'
    assert captured['command'] == [
        '/usr/bin/act',
        'push',
        '-W',
        str(tmp_path / '.config/ci/emulators/act.yml'),
        '-j',
        'ci-fast',
        '-P',
        'ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
        '--container-options',
        f'-v {manifest_mount}',
        '--env',
        f'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST={manifest_path}',
        '--env',
        'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=governance_facts',
        '--env',
        'DI_EFFECT_ACT_LOCAL_REQUIRED_MCP_SERVICES=openspec',
        '--container-architecture',
        'linux/arm64',
    ]
    assert captured['cleanup'] == {
        'root': tmp_path,
        'paths': (Path('var/tmp/ci/act/governance-facts.json'),),
    }
    assert 'DI_EFFECT_ACT_LOCAL_GOVERNANCE_FACTS_JSON=' not in ' '.join(captured['command'])


def test_run_keeps_large_local_changed_scope_payload_out_of_act_argv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'find_executable', lambda _name: '/usr/bin/act')

    def _fake_materialize(_root: object, **_kwargs: object) -> object:
        return LocalChangedScopeFacts(
            payload={'schema_version': 1, 'paths': ['tests/test_demo.py']},
            payload_json='{"paths":[' + ('"tests/test_demo.py",' * 5000) + ']}',
            manifest_rel='var/tmp/ci/act/governance-facts.json',
            env_bindings=(
                (
                    'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST',
                    'var/tmp/ci/act/governance-facts.json',
                ),
                ('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts'),
            ),
            cleanup_paths=(Path('var/tmp/ci/act/governance-facts.json'),),
            required_mcp_services=(),
        )

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result()

    monkeypatch.setattr(module, 'materialize_local_changed_scope_facts', _fake_materialize)
    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            event='push',
            workflow='.config/ci/emulators/act.matrix.yml',
            job='python-portability',
            dry_run=False,
            verbose=False,
            actor='',
            pull=False,
            platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            extra_args=[],
        )
    )

    command_text = ' '.join(captured['command'])
    assert code == 0
    assert 'DI_EFFECT_ACT_LOCAL_GOVERNANCE_FACTS_JSON=' not in command_text
    assert 'tests/test_demo.py' not in command_text
    assert len(command_text) < 2048


def test_normalize_runtime_args_supports_compact_runtime_surface() -> None:
    args = module._normalize_runtime_args(  # noqa: SLF001
        TestNamespace(
            runtime=[
                'dry-run',
                'verbose',
                'pull',
                'actor=bot',
                'platform-image=ubuntu-latest=custom',
            ]
        )
    )

    assert args.dry_run is True
    assert args.verbose is True
    assert args.pull is True
    assert args.actor == 'bot'
    assert args.platform_image == 'ubuntu-latest=custom'


def test_normalize_runtime_args_rejects_conflicting_runtime_tokens() -> None:
    with pytest.raises(typer.BadParameter, match='conflicting runtime setting for pull'):
        module._normalize_runtime_args(  # noqa: SLF001
            TestNamespace(runtime=['pull', 'pull=false'])
        )
