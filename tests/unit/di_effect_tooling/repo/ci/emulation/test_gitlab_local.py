"""Tests for the gitlab-ci-local emulation runtime."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.ci.emulation.gitlab_local as module
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.ci.emulation.local_changed_scope import LocalChangedScopeFacts
from tests._namespace import TestNamespace
from tests._namespace import command_result
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_build_command_includes_job_and_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module,
        'resolve_gitlab_ci_local_command',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )
    args = TestNamespace(
        pipeline_file='.gitlab-ci.yml',
        job='policy',
        list_jobs=True,
        dry_run=True,
        extra_args=['--shell-isolation'],
    )
    command = module.build_command(args=args)
    assert command[0] == '/usr/bin/gitlab-ci-local'
    assert '--file' in command
    assert '--list' in command
    assert '--dry-run' in command
    assert 'policy' in command


def test_build_command_keeps_relative_pipeline_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module,
        'resolve_gitlab_ci_local_command',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )
    args = TestNamespace(
        pipeline_file='.gitlab-ci.yml',
        job='',
        list_jobs=False,
        dry_run=False,
        extra_args=[],
    )
    command = module.build_command(args=args)
    file_index = command.index('--file') + 1
    assert command[file_index] == '.gitlab-ci.yml'


def test_run_executes_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'build_command',
        lambda **_kwargs: ['gitlab-ci-local', '--list'],
    )

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result()

    monkeypatch.setattr(module, 'run_command', _fake_run)
    code = module.run(
        TestNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=True,
            dry_run=False,
            extra_args=[],
        )
    )
    assert code == 0
    assert captured['command'][0] == 'gitlab-ci-local'


def test_run_injects_rsync_shim_that_excludes_git_dir(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    real_rsync = tmp_path / 'tools' / 'rsync'
    real_rsync.parent.mkdir(parents=True)
    write_text(real_rsync, '#!/bin/sh\n')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.shutil, 'which', lambda name: str(real_rsync) if name == 'rsync' else None
    )
    monkeypatch.setattr(
        module,
        'build_command',
        lambda **_kwargs: ['gitlab-ci-local', '--list'],
    )

    def _fake_run(command: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = kwargs.get('env')
        return command_result()

    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=True,
            dry_run=False,
            extra_args=[],
        )
    )

    shim_dir = tmp_path / 'var' / 'tmp' / 'ci' / 'gitlab-local' / 'bin'
    shim = shim_dir / 'rsync'
    assert code == 0
    assert captured['command'][0] == 'gitlab-ci-local'
    assert captured['env']['PATH'].split(os.pathsep)[0] == str(shim_dir)
    shim_text = read_text(shim)
    assert "--exclude '/.git/'" in shim_text
    assert "--exclude '/.git'" in shim_text


def test_run_injects_local_changed_scope_variables(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_gitlab_ci_local_command',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )

    def _fake_materialize(root: object, **kwargs: object) -> object:
        captured['materialize'] = {'root': root, **kwargs}
        return LocalChangedScopeFacts(
            payload={
                'schema_version': 1,
                'paths': ['openspec/changes/demo/specs/runtime-readiness/spec.md'],
            },
            payload_json='{"paths":["openspec/changes/demo/specs/runtime-readiness/spec.md"],"schema_version":1}',
            manifest_rel='var/tmp/ci/gitlab-local/governance-facts.json',
            env_bindings=(
                (
                    'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST',
                    'var/tmp/ci/gitlab-local/governance-facts.json',
                ),
                ('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts'),
            ),
            cleanup_paths=(Path('var/tmp/ci/gitlab-local/governance-facts.json'),),
            required_mcp_services=('openspec',),
        )

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result()

    monkeypatch.setattr(module, 'materialize_local_changed_scope_facts', _fake_materialize)
    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            pipeline_file='.config/ci/emulators/gitlab.yml',
            job='ci_fast',
            list_jobs=False,
            dry_run=False,
            extra_args=['--color=false'],
            validate_backend='none',
        )
    )

    assert code == 0
    assert captured['materialize'] == {
        'root': tmp_path,
        'output_path': module._LOCAL_SCOPE_MANIFEST,  # noqa: SLF001
    }
    manifest_path = tmp_path / 'var/tmp/ci/gitlab-local/governance-facts.json'
    manifest_mount = f'{manifest_path.parent}:{manifest_path.parent}:ro'
    assert captured['command'] == [
        '/usr/bin/gitlab-ci-local',
        '--file',
        '.config/ci/emulators/gitlab.yml',
        'ci_fast',
        '--volume',
        manifest_mount,
        '--variable',
        'DI_EFFECT_GITLAB_LOCAL_EMULATOR=1',
        '--variable',
        f'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST={manifest_path}',
        '--variable',
        'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=governance_facts',
        '--variable',
        'DI_EFFECT_GITLAB_LOCAL_REQUIRED_MCP_SERVICES=openspec',
        '--color=false',
    ]
    assert 'DI_EFFECT_GITLAB_LOCAL_GOVERNANCE_FACTS_JSON=' not in ' '.join(captured['command'])


def test_run_keeps_large_local_changed_scope_payload_out_of_gitlab_argv(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_gitlab_ci_local_command',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )

    def _fake_materialize(_root: object, **_kwargs: object) -> object:
        return LocalChangedScopeFacts(
            payload={'schema_version': 1, 'paths': ['tests/test_demo.py']},
            payload_json='{"paths":[' + ('"tests/test_demo.py",' * 5000) + ']}',
            manifest_rel='var/tmp/ci/gitlab-local/governance-facts.json',
            env_bindings=(
                (
                    'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST',
                    'var/tmp/ci/gitlab-local/governance-facts.json',
                ),
                ('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts'),
            ),
            cleanup_paths=(Path('var/tmp/ci/gitlab-local/governance-facts.json'),),
            required_mcp_services=(),
        )

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result()

    monkeypatch.setattr(module, 'materialize_local_changed_scope_facts', _fake_materialize)
    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            pipeline_file='.config/ci/emulators/gitlab.matrix.yml',
            job='python_portability_matrix',
            list_jobs=False,
            dry_run=False,
            extra_args=[],
            validate_backend='none',
        )
    )

    command_text = ' '.join(captured['command'])
    assert code == 0
    assert 'DI_EFFECT_GITLAB_LOCAL_EMULATOR=1' in command_text
    assert 'DI_EFFECT_GITLAB_LOCAL_GOVERNANCE_FACTS_JSON=' not in command_text
    assert 'tests/test_demo.py' not in command_text
    assert len(command_text) < 2048


def test_run_refuses_untracked_files_before_container_materialization(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_emit_lines(monkeypatch, module)
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_gitlab_ci_local_command',
        lambda: ['/usr/bin/gitlab-ci-local'],
    )

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        command_list = list(command)
        captured.setdefault('commands', []).append(command_list)
        if command_list[:3] == ['git', 'ls-files', '--others']:
            return command_result(stdout='packages/demo/new_command.py\n')
        return command_result()

    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            pipeline_file='.config/ci/emulators/gitlab.yml',
            job='ci_fast',
            list_jobs=False,
            dry_run=False,
            extra_args=[],
            validate_backend='none',
        )
    )

    assert code == 1
    assert captured['commands'] == [['git', 'ls-files', '--others', '--exclude-standard']]
    assert messages == [
        'GitLab local refused to run: gitlab-ci-local container materialization '
        'copies tracked/staged files and excludes untracked files. Stage or commit '
        'untracked files before running hosted CI emulation. Untracked paths: '
        'packages/demo/new_command.py'
    ]


def test_run_executes_validation_before_local_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_validate(**kwargs: object) -> int:  # noqa: ANN001
        captured['validation'] = kwargs
        return 0

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result()

    monkeypatch.setattr(module, 'run_gitlab_validation', _fake_validate)
    monkeypatch.setattr(
        module,
        'build_command',
        lambda **_kwargs: ['gitlab-ci-local', '--list'],
    )
    monkeypatch.setattr(module, 'run_command', _fake_run)

    code = module.run(
        TestNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=True,
            dry_run=False,
            extra_args=[],
            validate_backend='auto',
            validate_dry_run=True,
            validate_include_jobs=True,
            validate_ref='main',
            validate_extra_args=['--format', 'json'],
        )
    )

    assert code == 0
    assert captured['validation']['validator'] == 'auto'
    assert captured['validation']['pipeline_file'] == '.gitlab-ci.yml'
    assert captured['validation']['dry_run'] is True
    assert captured['command'][0] == 'gitlab-ci-local'


def test_run_short_circuits_when_validation_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'run_gitlab_validation', lambda **_kwargs: 2)
    monkeypatch.setattr(
        module,
        'build_command',
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError('should not build command')),
    )

    code = module.run(
        TestNamespace(
            pipeline_file='.gitlab-ci.yml',
            job='',
            list_jobs=False,
            dry_run=False,
            extra_args=[],
            validate_backend='glab',
            validate_dry_run=False,
            validate_include_jobs=False,
            validate_ref='',
            validate_extra_args=[],
        )
    )

    assert code == 2


def test_run_wraps_validation_configuration_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _raise(**_kwargs: object) -> NoReturn:  # noqa: ANN001
        raise ValueError('unsupported validator flags')

    monkeypatch.setattr(module, 'run_gitlab_validation', _raise)

    with pytest.raises(typer.BadParameter, match='unsupported validator flags'):
        module.run(
            TestNamespace(
                pipeline_file='.gitlab-ci.yml',
                job='',
                list_jobs=False,
                dry_run=False,
                extra_args=[],
                validate_backend='glab',
                validate_dry_run=True,
                validate_include_jobs=False,
                validate_ref='',
                validate_extra_args=[],
            )
        )


def test_normalize_validate_args_supports_compact_validate_surface() -> None:
    args = module._normalize_validate_args(  # noqa: SLF001
        TestNamespace(
            validate=[
                'glab',
                'dry-run',
                'include-jobs',
                'ref=main',
                'arg=--format',
                'arg=json',
            ]
        )
    )

    assert args.validate_backend == 'glab'
    assert args.validate_dry_run is True
    assert args.validate_include_jobs is True
    assert args.validate_ref == 'main'
    assert args.validate_extra_args == ['--format', 'json']


def test_normalize_validate_args_infers_auto_when_only_tuning_is_set() -> None:
    args = module._normalize_validate_args(  # noqa: SLF001
        TestNamespace(validate=['dry-run', 'arg=--format', 'arg=json'])
    )

    assert args.validate_backend == 'auto'
    assert args.validate_dry_run is True
    assert args.validate_extra_args == ['--format', 'json']


def test_normalize_validate_args_rejects_none_with_other_tokens() -> None:
    with pytest.raises(
        typer.BadParameter,
        match='validate=none cannot be combined with other validation settings',
    ):
        module._normalize_validate_args(  # noqa: SLF001
            TestNamespace(validate=['none', 'dry-run'])
        )
