"""Tests for design-prep terminal absorption account."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.design_prep.terminal as module

# ============================================================================
# Tests
# ============================================================================


def test_design_prep_terminal_maps_ledger_classifications_to_dispositions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    design_root = tmp_path / 'design-prep'
    primary_root.mkdir()
    design_root.mkdir()

    def _ledger(_primary_root: Path, **_kwargs: object) -> object:
        entries = (
            _entry('packages/same.py', 'absorbed_in_dev', False),
            _entry('docs/fact.md', 'useful_design_fact', True),
            _entry('packages/candidate.py', 'python_epoch_candidate', True),
            _entry('docs/p312.md', 'post_lts_deferred', True),
            _entry('docs/rejected.md', 'obsolete_or_rejected', True),
        )
        return {
            'schema_version': 'di-effect.design-prep-extraction-ledger.v1',
            'primary_root': primary_root.as_posix(),
            'design_prep_root': design_root.as_posix(),
            'design_prep_branch': 'task/kernel-convergence-design-prep',
            'present': True,
            'entry_count': len(entries),
            'visible_entry_count': len(entries),
            'omitted_entry_count': 0,
            'summary': {
                'classification_counts': {
                    'absorbed_in_dev': 1,
                    'useful_design_fact': 1,
                    'python_epoch_candidate': 1,
                    'post_lts_deferred': 1,
                    'obsolete_or_rejected': 1,
                }
            },
            'entries': entries,
        }

    def _git_command(root: Path, args: object) -> str:
        tokens = tuple(args)
        if tokens == ('worktree', 'list', '--porcelain'):
            return (
                f'worktree {primary_root.as_posix()}\n'
                'HEAD 820cbddaa111\n'
                'branch refs/heads/dev\n'
                '\n'
                f'worktree {design_root.as_posix()}\n'
                'HEAD 718312bd75e6\n'
                'branch refs/heads/task/kernel-convergence-design-prep\n'
                'locked retained quarry\n'
                '\n'
            )
        if tokens == ('status', '--short') and root == design_root:
            return ' M docs/fact.md\n'
        return ''

    monkeypatch.setattr(module, 'build_design_prep_extraction_ledger', _ledger)
    monkeypatch.setattr(module, '_git_command', _git_command)

    payload = module.build_design_prep_terminal_account(primary_root, max_entries=2)

    assert payload['ledger_entry_count'] == 5
    assert payload['accounted_entry_count'] == 5
    assert payload['visible_entry_count'] == 2
    assert payload['omitted_entry_count'] == 3
    assert payload['disposition_counts']['closed_absorbed'] == 1
    assert payload['disposition_counts']['queued_design_fact'] == 1
    assert payload['disposition_counts']['queued_epoch_candidate'] == 1
    assert payload['disposition_counts']['deferred_post_lts'] == 1
    assert payload['disposition_counts']['closed_rejected'] == 1
    assert payload['ready_for_deletion'] is False
    assert payload['worktree_state']['locked'] is True
    assert payload['policy']['mutates_design_prep'] is False


def test_design_prep_terminal_reports_absent_worktree_without_mutation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    primary_root.mkdir()
    monkeypatch.setattr(
        module,
        'build_design_prep_extraction_ledger',
        lambda _primary_root, **_kwargs: {
            'schema_version': 'di-effect.design-prep-extraction-ledger.v1',
            'design_prep_root': '',
            'present': False,
            'entry_count': 0,
            'summary': {'classification_counts': {}},
            'entries': (),
        },
    )
    monkeypatch.setattr(module, '_git_command', lambda _root, _args: '')

    payload = module.build_design_prep_terminal_account(primary_root)

    assert payload['present'] is False
    assert payload['accounted_entry_count'] == 0
    assert payload['worktree_state']['present'] is False
    assert payload['policy']['read_only'] is True


def test_design_prep_terminal_applies_tracked_resolution_overrides(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    design_root = tmp_path / 'design-prep'
    primary_root.mkdir()
    design_root.mkdir()
    monkeypatch.setattr(
        module,
        'build_design_prep_extraction_ledger',
        lambda _primary_root, **_kwargs: {
            'schema_version': 'di-effect.design-prep-extraction-ledger.v1',
            'primary_root': primary_root.as_posix(),
            'design_prep_root': design_root.as_posix(),
            'design_prep_branch': 'task/kernel-convergence-design-prep',
            'present': True,
            'entry_count': 1,
            'summary': {'classification_counts': {'useful_design_fact': 1}},
            'entries': (_entry('docs/fact.md', 'useful_design_fact', True),),
        },
    )
    monkeypatch.setattr(module, '_git_command', lambda _root, _args: '')
    monkeypatch.setattr(
        module,
        'load_design_prep_resolution_rules',
        lambda _root, **_kwargs: (
            {
                'path': 'docs/fact.md',
                'selector_kind': 'path',
                'selector': 'docs/fact.md',
                'decision': 'rejected',
                'reason': 'superseded',
                'evidence': ('docs/fact.md',),
                'resolved_by': 'test',
                'date': '2026-05-17',
            },
        ),
    )

    payload = module.build_design_prep_terminal_account(primary_root)

    assert payload['disposition_counts']['closed_rejected'] == 1
    assert 'queued_design_fact' not in payload['disposition_counts']
    assert payload['resolution_counts']['rejected'] == 1
    assert payload['entries'][0]['resolution_decision'] == 'rejected'


def test_design_prep_terminal_applies_prefix_resolution_rules(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    design_root = tmp_path / 'design-prep'
    primary_root.mkdir()
    design_root.mkdir()
    monkeypatch.setattr(
        module,
        'build_design_prep_extraction_ledger',
        lambda _primary_root, **_kwargs: {
            'schema_version': 'di-effect.design-prep-extraction-ledger.v1',
            'primary_root': primary_root.as_posix(),
            'design_prep_root': design_root.as_posix(),
            'design_prep_branch': 'task/kernel-convergence-design-prep',
            'present': True,
            'entry_count': 2,
            'summary': {'classification_counts': {'python_epoch_candidate': 2}},
            'entries': (
                _entry('scripts/checks/check_doc.py', 'python_epoch_candidate', True),
                _entry('packages/current.py', 'python_epoch_candidate', True),
            ),
        },
    )
    monkeypatch.setattr(module, '_git_command', lambda _root, _args: '')
    monkeypatch.setattr(
        module,
        'load_design_prep_resolution_rules',
        lambda _root, **_kwargs: (
            {
                'path_prefix': 'scripts/',
                'selector_kind': 'path_prefix',
                'selector': 'scripts/',
                'decision': 'rejected',
                'reason': 'retired executable surface',
                'evidence': ('AGENTS.md',),
                'resolved_by': 'test',
                'date': '2026-05-18',
            },
        ),
    )

    payload = module.build_design_prep_terminal_account(primary_root)

    assert payload['disposition_counts']['closed_rejected'] == 1
    assert payload['disposition_counts']['queued_epoch_candidate'] == 1
    assert payload['entries'][0]['resolution_decision'] == 'rejected'


def test_design_prep_terminal_applies_filtered_prefix_resolution_rules(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    design_root = tmp_path / 'design-prep'
    primary_root.mkdir()
    design_root.mkdir()
    monkeypatch.setattr(
        module,
        'build_design_prep_extraction_ledger',
        lambda _primary_root, **_kwargs: {
            'schema_version': 'di-effect.design-prep-extraction-ledger.v1',
            'primary_root': primary_root.as_posix(),
            'design_prep_root': design_root.as_posix(),
            'design_prep_branch': 'task/kernel-convergence-design-prep',
            'present': True,
            'entry_count': 2,
            'summary': {
                'classification_counts': {
                    'useful_design_fact': 1,
                    'post_lts_deferred': 1,
                }
            },
            'entries': (
                _entry('docs/decisions/adr/fact.md', 'useful_design_fact', False),
                _entry('docs/future/fact.md', 'post_lts_deferred', False),
            ),
        },
    )
    monkeypatch.setattr(module, '_git_command', lambda _root, _args: '')
    monkeypatch.setattr(
        module,
        'load_design_prep_resolution_rules',
        lambda _root, **_kwargs: (
            {
                'path_prefix': 'docs/',
                'selector_kind': 'path_prefix',
                'selector': 'docs/',
                'match_classification': 'useful_design_fact',
                'match_top_level': 'docs',
                'match_requires_openspec': False,
                'decision': 'absorbed',
                'reason': 'absorbed bounded docs fact slice',
                'evidence': ('docs/operations/closeout/design-prep-terminal-absorption.md',),
                'resolved_by': 'test',
                'date': '2026-05-19',
            },
        ),
    )

    payload = module.build_design_prep_terminal_account(primary_root)

    assert payload['disposition_counts']['closed_absorbed'] == 1
    assert payload['disposition_counts']['deferred_post_lts'] == 1
    assert 'queued_design_fact' not in payload['disposition_counts']


def _entry(path: str, classification: str, requires_openspec: bool) -> object:
    return {
        'path': path,
        'classification': classification,
        'status_kind': 'modified',
        'top_level': path.split('/', 1)[0],
        'extension': path.rsplit('.', 1)[-1],
        'same_as_dev': classification == 'absorbed_in_dev',
        'requires_openspec': requires_openspec,
    }
