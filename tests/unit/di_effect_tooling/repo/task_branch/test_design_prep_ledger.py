"""Tests for design-prep extraction ledger."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.task_branch import design_prep_ledger as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_design_prep_ledger_classifies_dirty_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    design_root = tmp_path / 'design-prep'
    primary_root.mkdir()
    design_root.mkdir()
    write_text_fixture(primary_root / 'packages' / 'same.py', 'same\n')
    write_text_fixture(design_root / 'packages' / 'same.py', 'same\n')
    write_text_fixture(design_root / 'docs' / 'target.md', 'Python 3.12 and SeaTunnel target\n')
    write_text_fixture(primary_root / 'packages' / 'candidate.py', 'old\n')
    write_text_fixture(design_root / 'packages' / 'candidate.py', 'new\n')
    write_text_fixture(primary_root / 'docs' / 'old.md', 'old\n')

    monkeypatch.setattr(
        module,
        '_git_command',
        lambda _root, _args: (
            ' M packages/same.py\nA  docs/target.md\n M packages/candidate.py\n D docs/old.md\n'
        ),
    )

    payload = module.build_design_prep_extraction_ledger(
        primary_root,
        design_prep_root=design_root,
    )

    entries = {entry['path']: entry for entry in payload['entries']}
    assert entries['packages/same.py']['classification'] == 'absorbed_in_dev'
    assert entries['docs/target.md']['classification'] == 'post_lts_deferred'
    assert entries['packages/candidate.py']['classification'] == 'py36_compatible_candidate'
    assert entries['docs/old.md']['classification'] == 'obsolete_or_rejected'
    assert entries['packages/candidate.py']['requires_openspec'] is True
    assert payload['summary']['classification_counts']['absorbed_in_dev'] == 1


def test_design_prep_ledger_locates_retained_worktree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    design_root = tmp_path / 'design-prep'
    primary_root.mkdir()
    design_root.mkdir()
    write_text_fixture(design_root / 'rules' / 'coordination.md', 'useful fact\n')

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                'worktree {}\n'
                'branch refs/heads/dev\n'
                '\n'
                'worktree {}\n'
                'branch refs/heads/task/kernel-convergence-design-prep\n'
                '\n'
            ).format(primary_root.as_posix(), design_root.as_posix())
        if tokens == ('status', '--short') and root == design_root:
            return ' M rules/coordination.md\n'
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_design_prep_extraction_ledger(primary_root)

    assert payload['present'] is True
    assert payload['design_prep_root'] == design_root.resolve().as_posix()
    assert payload['entries'][0]['classification'] == 'useful_design_fact'


def test_design_prep_ledger_handles_missing_retained_worktree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, '_git_command', lambda _root, _args: '')

    payload = module.build_design_prep_extraction_ledger(tmp_path)

    assert payload['present'] is False
    assert payload['entry_count'] == 0
    assert payload['policy']['read_only'] is True
