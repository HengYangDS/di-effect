"""Tests for autonomy coordination status projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.autonomy.coordination_status as module
from di_effect_tooling.repo.autonomy.artifacts.longrun import (
    AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON,
)
from di_effect_tooling.repo.autonomy.longrun.checkpoint import build_longrun_checkpoint
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_preservation_entry(
    preservation_root: Path,
    *,
    batch: str,
    task: str,
    head: str,
) -> None:
    task_dir = preservation_root / batch / task
    task_dir.mkdir(parents=True)
    (task_dir / 'branch-head.txt').write_text(head + '\n', encoding='utf-8')
    (task_dir / f'{task}.bundle').write_text('bundle\n', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_autonomy_coordination_status_summarizes_worktrees_openspec_and_longrun(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    worktree_path = tmp_path / 'task-worktree'
    worktree_path.mkdir()
    residue_path = tmp_path.parent / f'{tmp_path.name}-old-task'
    residue_path.mkdir()
    change_path = tmp_path / 'openspec' / 'changes' / 'demo-change'
    change_path.mkdir(parents=True)
    checkpoint_path = tmp_path / AUTONOMY_LONGRUN_LATEST_CHECKPOINT_JSON
    checkpoint_path.parent.mkdir(parents=True)
    write_json_mapping_file(
        checkpoint_path,
        build_longrun_checkpoint(
            goal='finish batch',
            phase_specs=('implementation:Implementation:in_progress:continue coding',),
            generated_at='2026-05-15T00:00:00Z',
        ),
    )

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                f'worktree {tmp_path.as_posix()}\n'
                'HEAD 820cbddaa111\n'
                'branch refs/heads/dev\n'
                '\n'
                f'worktree {worktree_path.as_posix()}\n'
                'HEAD 123456789abc\n'
                'branch refs/heads/task/demo\n'
                '\n'
            )
        if tokens == ('status', '--short') and root == worktree_path:
            return ' M packages/example.py\n'
        if tokens == ('status', '--short'):
            return ''
        if tokens == ('rev-parse', '--abbrev-ref', 'HEAD'):
            return 'dev\n'
        if tokens == ('rev-parse', '--short', 'HEAD'):
            return '820cbdd\n'
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_autonomy_coordination_status(root=tmp_path)

    assert payload['schema_version'] == 'di-effect.autonomy-coordination-status.v1'
    assert payload['worktrees']['count'] == 2
    assert payload['worktrees']['rows'][1]['role'] == 'task'
    assert payload['worktrees']['rows'][1]['dirty'] is True
    assert payload['worktrees']['rows'][1]['changed_path_preview'] == ['packages/example.py']
    assert payload['openspec']['active_change_count'] == 1
    assert payload['longrun']['active_phase_id'] == 'implementation'
    assert payload['storage']['preservation_present'] is False
    assert payload['storage']['sibling_residue_count'] == 1
    assert payload['storage']['sibling_residue_preview'] == [residue_path.resolve().as_posix()]
    assert payload['bounded_history']['status'] == 'bounded'
    assert payload['bounded_history']['summary_strategy'] == 'count-and-reference'
    assert payload['bounded_history']['policy']['embeds_full_history'] is False
    assert 'openspec/changes/archive' in payload['bounded_history']['archive_refs']
    assert payload['attention']['reason'] == 'dirty-peer-worktree'
    assert payload['policy']['mutates_repository'] is False


def test_autonomy_coordination_status_cli_emits_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: object,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_git_command', lambda _root, _args: '')

    exit_code = module.main(['--output', 'json'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['scope'] == 'agentic-coordination-readonly-status'
    assert payload['longrun']['status'] == 'missing'


def test_autonomy_coordination_status_monitors_retained_design_prep_without_blocking(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    design_prep_path = tmp_path / 'design-prep'
    design_prep_path.mkdir()

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                f'worktree {tmp_path.as_posix()}\n'
                'HEAD ff00c937c1d6\n'
                'branch refs/heads/dev\n'
                '\n'
                f'worktree {design_prep_path.as_posix()}\n'
                'HEAD 718312bd75e6\n'
                'branch refs/heads/task/kernel-convergence-design-prep\n'
                '\n'
            )
        if tokens == ('status', '--short') and root == design_prep_path:
            return ' M .config/README.md\n'
        if tokens == ('status', '--short'):
            return ''
        if tokens == ('rev-parse', '--abbrev-ref', 'HEAD'):
            return 'dev\n'
        if tokens == ('rev-parse', '--short', 'HEAD'):
            return 'ff00c93\n'
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_autonomy_coordination_status(root=tmp_path)

    assert payload['worktrees']['rows'][1]['role'] == 'design-prep'
    assert payload['worktrees']['rows'][1]['dirty'] is True
    assert payload['attention']['state'] == 'monitor'
    assert payload['attention']['reason'] == 'retained-design-prep-worktree'


def test_autonomy_coordination_status_uses_primary_root_for_storage_health(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'primary'
    task_root = tmp_path / 'primary-task-demo'
    primary_root.mkdir()
    task_root.mkdir()
    (primary_root / '.git' / 'worktrees' / 'task-demo').mkdir(parents=True)
    (task_root / '.git').write_text(
        f'gitdir: {primary_root.as_posix()}/.git/worktrees/task-demo\n',
        encoding='utf-8',
    )
    preservation_root = tmp_path / 'preservation-primary'
    _write_preservation_entry(
        preservation_root,
        batch='branch-cleanup-20260516_010101',
        task='task-demo',
        head='abc123',
    )
    residue_path = tmp_path / 'primary-old-task'
    residue_path.mkdir()

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                f'worktree {primary_root.as_posix()}\n'
                'HEAD 820cbddaa111\n'
                'branch refs/heads/dev\n'
                '\n'
                f'worktree {task_root.as_posix()}\n'
                'HEAD 123456789abc\n'
                'branch refs/heads/task/demo\n'
                '\n'
            )
        if tokens == ('status', '--short'):
            return ''
        if tokens == ('rev-parse', '--abbrev-ref', 'HEAD'):
            return 'task/demo\n'
        if tokens == ('rev-parse', '--short', 'HEAD'):
            return '1234567\n'
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_autonomy_coordination_status(root=task_root)

    assert payload['storage']['primary_root'] == primary_root.resolve().as_posix()
    assert payload['storage']['preservation_present'] is True
    assert payload['storage']['preservation_root'] == preservation_root.resolve().as_posix()
    assert payload['storage']['sibling_residue_preview'] == [residue_path.resolve().as_posix()]


def test_autonomy_coordination_status_command_is_registered() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.autonomy.coordination-status')

    assert spec is not None
    assert spec.path == ('repo', 'autonomy', 'coordination-status')
    assert spec.module == 'di_effect_tooling.repo.autonomy.coordination_status'
