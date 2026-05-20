"""Tests for design-prep terminal slice queue."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.design_prep.slices as module

# ============================================================================
# Private Helpers
# ============================================================================


def _terminal_payload(tmp_path: Path, *, entries: object) -> object:
    return {
        'schema_version': 'di-effect.design-prep-terminal-account.v1',
        'primary_root': tmp_path.as_posix(),
        'design_prep_root': (tmp_path / 'design-prep').as_posix(),
        'design_prep_branch': 'task/kernel-convergence-design-prep',
        'accounted_entry_count': len(entries),
        'entries': entries,
    }


def _entry(path: str, disposition: str, top_level: str, requires_openspec: bool) -> object:
    return {
        'path': path,
        'disposition': disposition,
        'classification': disposition,
        'top_level': top_level,
        'requires_openspec': requires_openspec,
    }


# ============================================================================
# Tests
# ============================================================================


def test_design_prep_slices_group_open_terminal_entries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _terminal_payload(
        tmp_path,
        entries=(
            _entry('docs/a.md', 'queued_design_fact', 'docs', True),
            _entry('docs/b.md', 'queued_design_fact', 'docs', True),
            _entry('packages/a.py', 'queued_epoch_candidate', 'packages', True),
            _entry('docs/p312.md', 'deferred_post_lts', 'docs', True),
            _entry('docs/closed.md', 'closed_absorbed', 'docs', False),
        ),
    )
    monkeypatch.setattr(
        module, 'build_design_prep_terminal_account', lambda *_args, **_kwargs: terminal
    )

    payload = module.build_design_prep_terminal_slice_queue(
        tmp_path,
        max_paths_per_slice=1,
    )

    slices = {item['slice_id']: item for item in payload['slices']}
    assert payload['entry_count'] == 4
    assert payload['disposition_counts']['queued_design_fact'] == 2
    assert 'closed_absorbed' not in payload['disposition_counts']
    assert slices['design-prep/queued-design-fact/docs/openspec']['count'] == 2
    assert slices['design-prep/queued-design-fact/docs/openspec']['path_preview'] == ('docs/a.md',)
    assert slices['design-prep/queued-design-fact/docs/openspec']['omitted_path_count'] == 1
    assert (
        slices['design-prep/queued-design-fact/docs/openspec']['absorption_batch']['entry_count']
        == 2
    )
    assert (
        slices['design-prep/queued-design-fact/docs/openspec']['absorption_batch'][
            'resolution_policy_ref'
        ]
        == '.config/tooling/repo/design_prep_resolutions.toml'
    )
    assert (
        slices['design-prep/queued-epoch-candidate/packages/openspec']['current_lts_actionable']
        is True
    )
    assert slices['design-prep/deferred-post-lts/docs/openspec']['current_lts_actionable'] is False
    assert payload['current_lts_terminal'] is False
    assert payload['policy']['mutates_design_prep'] is False


def test_design_prep_slices_can_include_closed_and_filter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _terminal_payload(
        tmp_path,
        entries=(
            _entry('docs/closed.md', 'closed_absorbed', 'docs', False),
            _entry('rules/fact.md', 'queued_design_fact', 'rules', True),
            _entry('packages/candidate.py', 'queued_epoch_candidate', 'packages', True),
        ),
    )
    monkeypatch.setattr(
        module, 'build_design_prep_terminal_account', lambda *_args, **_kwargs: terminal
    )

    payload = module.build_design_prep_terminal_slice_queue(
        tmp_path,
        disposition='closed_absorbed',
        include_closed=True,
    )

    assert payload['entry_count'] == 1
    assert payload['slice_count'] == 1
    assert payload['slices'][0]['slice_id'] == 'design-prep/closed-absorbed/docs/no-openspec'
    assert payload['slices'][0]['action'] == 'closed_no_action'
    assert payload['slices'][0]['current_lts_actionable'] is False


def test_design_prep_slices_limits_visible_slice_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _terminal_payload(
        tmp_path,
        entries=(
            _entry('docs/a.md', 'queued_design_fact', 'docs', True),
            _entry('rules/a.md', 'queued_design_fact', 'rules', True),
            _entry('packages/a.py', 'queued_epoch_candidate', 'packages', True),
        ),
    )
    monkeypatch.setattr(
        module, 'build_design_prep_terminal_account', lambda *_args, **_kwargs: terminal
    )

    payload = module.build_design_prep_terminal_slice_queue(tmp_path, max_slices=2)

    assert payload['slice_count'] == 3
    assert payload['visible_slice_count'] == 2
    assert payload['omitted_slice_count'] == 1
    assert len(payload['recommended_slice_ids']) == 3


def test_design_prep_slices_treat_empty_retained_queue_as_current_lts_terminal(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _terminal_payload(tmp_path, entries=())
    monkeypatch.setattr(
        module, 'build_design_prep_terminal_account', lambda *_args, **_kwargs: terminal
    )

    payload = module.build_design_prep_terminal_slice_queue(tmp_path)

    assert payload['entry_count'] == 0
    assert payload['slice_count'] == 0
    assert payload['current_lts_actionable_count'] == 0
    assert payload['current_lts_terminal'] is True
