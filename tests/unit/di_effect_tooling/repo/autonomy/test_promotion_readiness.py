"""Tests for strict promotion-readiness projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence

import pytest

import di_effect_tooling.repo.autonomy.promotion_readiness as module
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from tests._json import parse_json_mapping_text
from tests._namespace import command_result

# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_payload(*, active_changes: int = 0, attention: str = 'clear') -> object:
    return {
        'attention': {
            'state': attention,
            'reason': 'dirty-peer-worktree' if attention == 'attention-required' else '',
            'next_action': 'resolve coordination',
        },
        'openspec': {
            'active_change_count': active_changes,
        },
        'worktrees': {
            'rows': [],
        },
    }


def _host_ref(*, ready: bool = True) -> object:
    return {
        'ready': ready,
        'env_exists': ready,
        'command_ready': ready,
        'requirements_synced': ready,
        'python_path': '/repo/.pixi/envs/di-effect/bin/python' if ready else '',
        'sync_proof_path': 'proof.json' if ready else '',
        'requirements_path': 'requirements-dev.lock',
        'issues': () if ready else ('host env is not import-ready',),
    }


def _workspace_ref(
    *, branch: str = 'dev', dirty: bool = False, upstream: str = 'origin/dev'
) -> object:
    return {
        'branch': branch,
        'head': 'abc1234',
        'dirty': dirty,
        'upstream': upstream,
    }


def _patch_common(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda root: root)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_host_env_ref', lambda _root: _host_ref(ready=True))
    monkeypatch.setattr(module, '_workspace_ref', lambda _root: _workspace_ref())
    monkeypatch.setattr(
        module,
        'build_autonomy_coordination_status',
        lambda **_kwargs: _coordination_payload(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_artifact_graph_exposes_generators_checks_and_catalog_refs() -> None:
    graph = module.artifact_graph_entries()
    docos = next(entry for entry in graph if entry.artifact_id == 'docos-control')

    assert 'docs/_meta/catalog.json' in docos.artifact_refs
    assert docos.generator_command == 'di-effect docs artifacts control'
    assert docos.check_command == 'di-effect docs artifacts control --check'


def test_readiness_gate_graph_frontloads_late_strict_push_repairs() -> None:
    gates = module._check_commands(
        module.artifact_graph_entries(),
        markdown_targets=('docs/example.md',),
    )
    gate_ids = [gate.gate_id for gate in gates]

    assert 'strict-mdformat' in gate_ids
    assert 'module-dependency-contracts' in gate_ids
    strict_mdformat = next(gate for gate in gates if gate.gate_id == 'strict-mdformat')
    module_dependency = next(
        gate for gate in gates if gate.gate_id == 'module-dependency-contracts'
    )
    assert strict_mdformat.command == (
        './di-effect',
        'docs',
        'check',
        'quality',
        'markdown-format',
        '--cache',
        'docs/example.md',
    )
    assert strict_mdformat.remediation_command == (
        'di-effect docs format markdown --include-ssot docs/example.md'
    )
    assert module_dependency.command == (
        './di-effect',
        'repo',
        'check',
        'dependencies',
        'module-contracts',
        '--changed-only',
    )


def test_changed_markdown_targets_use_upstream_diff_and_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'docs' / 'changed.md').write_text('# Changed\n', encoding='utf-8')
    (tmp_path / 'docs' / 'dirty.md').write_text('# Dirty\n', encoding='utf-8')
    (tmp_path / 'packages').mkdir()
    (tmp_path / 'packages' / 'changed.py').write_text('x = 1\n', encoding='utf-8')

    def _git_text(root: Path, command: Sequence[str]) -> str:
        assert root == tmp_path
        if tuple(command) == ('git', 'branch', '--show-current'):
            return 'dev'
        if command[-1:] == ('@{u}',):
            return 'origin/dev'
        if command[:3] == ('git', 'diff', '--name-only'):
            return 'docs/changed.md\npackages/changed.py\n'
        if tuple(command) == ('git', 'status', '--porcelain'):
            return ' M docs/dirty.md\n?? docs/new-note.txt\n'
        return ''

    monkeypatch.setattr(module, '_git_text', _git_text)

    assert module._changed_markdown_targets(tmp_path) == (
        'docs/changed.md',
        'docs/dirty.md',
    )


def test_readiness_fails_closed_until_strict_checks_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_common(monkeypatch, tmp_path)

    payload = module.build_promotion_readiness_payload(root=tmp_path, run_checks=False)

    assert payload['promotion_ready'] is False
    assert 'strict-readiness-checks-not-run' in payload['blocking_gates']
    assert payload['artifact_graph'][0]['artifact_id'] == 'docos-control'
    assert payload['required_actions'][0] == (
        'di-effect repo autonomy promotion-readiness --run-checks --strict'
    )


def test_readiness_blocks_host_env_before_running_external_gates(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_common(monkeypatch, tmp_path)
    monkeypatch.setattr(module, '_host_env_ref', lambda _root: _host_ref(ready=False))

    def _unexpected_runner(_command: Sequence[str], _root: Path) -> object:
        raise AssertionError('external gates must not run when host env is not ready')

    payload = module.build_promotion_readiness_payload(
        root=tmp_path,
        run_checks=True,
        command_runner=_unexpected_runner,
    )

    assert payload['promotion_ready'] is False
    assert 'host-env-not-ready' in payload['blocking_gates']
    assert payload['gate_results'][0]['status'] == 'skipped'
    assert payload['gate_results'][0]['detail'] == 'host-env-not-ready'
    assert 'di-effect env apply' in payload['required_actions']


def test_readiness_reports_failed_gate_with_remediation_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_common(monkeypatch, tmp_path)

    def _runner(command: Sequence[str], _root: Path) -> object:
        if tuple(command[:4]) == ('./di-effect', 'docs', 'artifacts', 'control'):
            return command_result(returncode=1, stdout='Out of date: docs/_meta/catalog.json')
        return command_result(returncode=0, stdout='ok')

    payload = module.build_promotion_readiness_payload(
        root=tmp_path,
        run_checks=True,
        command_runner=_runner,
    )

    assert payload['promotion_ready'] is False
    assert 'gate:docos-control' in payload['blocking_gates']
    assert 'di-effect docs artifacts control' in payload['required_actions']
    failed = [row for row in payload['gate_results'] if row['status'] == 'failed']
    assert failed[0]['gate_id'] == 'docos-control'
    assert failed[0]['detail'] == 'Out of date: docs/_meta/catalog.json'


def test_readiness_reports_module_dependency_gate_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_common(monkeypatch, tmp_path)

    def _runner(command: Sequence[str], _root: Path) -> object:
        module_contracts_prefix = (
            './di-effect',
            'repo',
            'check',
            'dependencies',
            'module-contracts',
        )
        if tuple(command[:5]) == module_contracts_prefix:
            return command_result(returncode=1, stdout='module dependency violation')
        return command_result(returncode=0, stdout='ok')

    payload = module.build_promotion_readiness_payload(
        root=tmp_path,
        run_checks=True,
        command_runner=_runner,
    )

    assert payload['promotion_ready'] is False
    assert 'gate:module-dependency-contracts' in payload['blocking_gates']
    assert 'di-effect repo check dependencies module-contracts' in payload['required_actions']


def test_publication_stage_blocks_active_openspec_change(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_common(monkeypatch, tmp_path)
    monkeypatch.setattr(
        module,
        'build_autonomy_coordination_status',
        lambda **_kwargs: _coordination_payload(active_changes=1),
    )

    payload = module.build_promotion_readiness_payload(
        root=tmp_path,
        stage='publication',
        run_checks=True,
        command_runner=lambda _command, _root: command_result(returncode=0, stdout='ok'),
    )

    assert 'active-openspec-change' in payload['blocking_gates']


def test_task_closeout_stage_checks_effective_task_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'primary'
    task_root = tmp_path / 'task'
    primary_root.mkdir()
    task_root.mkdir()
    coordination_roots = []
    gate_roots = []

    monkeypatch.setattr(module, 'resolve_primary_checkout_root', lambda _root: primary_root)
    monkeypatch.setattr(module, 'repo_root', lambda: task_root)
    monkeypatch.setattr(
        module,
        '_host_env_ref',
        lambda root: _host_ref(ready=root == primary_root),
    )
    monkeypatch.setattr(
        module,
        '_workspace_ref',
        lambda root: _workspace_ref(
            branch='task/example' if root == task_root else 'dev',
            dirty=root == task_root,
            upstream='' if root == task_root else 'origin/dev',
        ),
    )

    def _coordination_status(*, root: Path) -> object:
        coordination_roots.append(root)
        return _coordination_payload()

    def _runner(_command: Sequence[str], root: Path) -> object:
        gate_roots.append(root)
        return command_result(returncode=0, stdout='ok')

    monkeypatch.setattr(module, 'build_autonomy_coordination_status', _coordination_status)

    payload = module.build_promotion_readiness_payload(
        root=task_root,
        stage='task-closeout',
        run_checks=True,
        command_runner=_runner,
    )

    assert payload['primary_root'] == primary_root.as_posix()
    assert payload['promotion_root'] == task_root.as_posix()
    assert payload['workspace']['branch'] == 'task/example'
    assert 'dirty-promotion-worktree' in payload['blocking_gates']
    assert coordination_roots == [primary_root]
    assert gate_roots
    assert set(gate_roots) == {task_root}


def test_readiness_cli_emits_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _patch_common(monkeypatch, tmp_path)

    exit_code = module.main(['--output', 'json'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['schema_version'] == 'di-effect.autonomy-promotion-readiness.v1'


def test_host_env_ref_uses_env_doctor_process_boundary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = []
    env_roots = []

    def _run_command(command: Sequence[str], **kwargs: object) -> object:
        commands.append(tuple(command))
        env = kwargs.get('env')
        if isinstance(env, dict):
            env_roots.append(env.get('DI_EFFECT_REPO_ROOT'))
        return command_result(
            returncode=0,
            stdout='\n'.join(
                (
                    'python_path=/repo/.pixi/envs/di-effect/bin/python3.12',
                    'requirements=/repo/.config/requirements/requirements-dev.lock',
                    'requirements_status=ready',
                    'requirements_proof=/repo/.pixi/host_env/proofs/di-effect/dev.json',
                    'command_status=ready',
                    'status=ready',
                )
            ),
        )

    monkeypatch.setattr(module, 'run_command', _run_command)

    payload = module._host_env_ref(tmp_path)

    assert commands == [('./di-effect', 'env', 'doctor')]
    assert env_roots == [tmp_path.resolve().as_posix()]
    assert payload['ready'] is True
    assert payload['command_ready'] is True
    assert payload['requirements_synced'] is True
    assert payload['sync_proof_path'] == '/repo/.pixi/host_env/proofs/di-effect/dev.json'


def test_promotion_readiness_command_plane_registration_is_importable() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.autonomy.promotion-readiness')

    assert spec is not None
    assert spec.path == ('repo', 'autonomy', 'promotion-readiness')
    assert spec.kind == 'callable'
    assert spec.module == 'di_effect_tooling.repo.autonomy.promotion_readiness'
