"""Tests for design-prep deferred post-LTS pack ledger."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.design_prep.deferred_packs as module
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)

# ============================================================================
# Tests
# ============================================================================


def test_design_prep_deferred_pack_ledger_groups_terminal_deferred_slices(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_design_prep_terminal_slice_queue',
        lambda *_args, **_kwargs: {
            'schema_version': 'di-effect.design-prep-terminal-slices.v1',
            'primary_root': tmp_path.as_posix(),
            'design_prep_root': (tmp_path / 'design-prep').as_posix(),
            'design_prep_branch': 'task/kernel-convergence-design-prep',
            'entry_count': 4,
            'current_lts_actionable_count': 0,
            'slices': (
                _slice('docs', 'docs/a.md', 'docs/b.md', count=2),
                _slice('openspec', 'openspec/a/spec.md', count=1),
                _slice('tests', 'tests/a.py', count=1),
            ),
        },
    )

    payload = module.build_design_prep_deferred_pack_ledger(
        tmp_path,
        max_paths_per_pack=1,
    )

    packs = {row['pack_id']: row for row in payload['packs']}
    assert payload['schema_version'] == 'di-effect.design-prep-deferred-pack-ledger.v1'
    assert payload['entry_count'] == 4
    assert payload['pack_count'] == 3
    assert payload['current_lts_terminal'] is True
    assert payload['current_lts_actionable_count'] == 0
    assert payload['recommended_pack_id'] == 'post-lts/target-capability-proposals'
    assert payload['recommended_transition_candidate_id'] == (
        'python312-epoch/post-lts-target-capability-proposals'
    )
    assert payload['recommended_task_branch'] == (
        'task/post-lts-target-capability-proposals-transition'
    )
    assert packs['post-lts/docs-taxonomy-and-architecture']['entry_count'] == 2
    assert packs['post-lts/docs-taxonomy-and-architecture']['path_preview'] == ['docs/a.md']
    assert packs['post-lts/docs-taxonomy-and-architecture']['omitted_path_count'] == 1
    assert packs['post-lts/target-capability-proposals']['requires_openspec'] is True
    assert packs['post-lts/target-capability-proposals']['transition_rank'] == 10
    assert packs['post-lts/target-capability-proposals']['selected_for_transition'] is True
    assert packs['post-lts/target-capability-proposals']['prerequisite_refs'] == [
        'post-LTS backend boundary',
        'provider execution proof lanes',
        'Python floor activation decision',
    ]
    assert (
        module.DESIGN_PREP_DEFERRED_PACK_REPORT_REF
        in (packs['post-lts/target-capability-proposals']['evidence_refs'])
    )
    assert packs['post-lts/future-proof-lanes']['claims_current_support'] is False
    assert payload['policy']['promotes_deferred_to_current_lts'] is False
    assert payload['policy']['retains_design_prep_worktree'] is True


def test_design_prep_deferred_pack_summary_is_bounded(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        'build_design_prep_terminal_slice_queue',
        lambda *_args, **_kwargs: {
            'schema_version': 'di-effect.design-prep-terminal-slices.v1',
            'entry_count': 1,
            'current_lts_actionable_count': 0,
            'slices': (_slice('README.md', 'README.md', count=1),),
        },
    )

    payload = module.build_design_prep_deferred_pack_ledger(tmp_path)
    lines = module.design_prep_deferred_pack_summary_lines(payload)

    assert lines[0] == 'schema: di-effect.design-prep-deferred-pack-ledger.v1'
    assert lines[1] == 'packs: 1 entries=1 current_lts_actionable=0'
    assert lines[3] == (
        'recommended: post-lts/repo-narrative '
        'candidate=python312-epoch/post-lts-repo-narrative '
        'branch=task/post-lts-repo-narrative-transition'
    )
    assert lines[-1].startswith('- post-lts/repo-narrative rank=60 entries=1')


def test_design_prep_deferred_pack_command_is_registered() -> None:
    spec = resolve_command_plane_command_spec_for_tool(
        'repo.task-branch.design-prep-deferred-packs'
    )

    assert spec is not None
    assert spec.path == ('repo', 'task-branch', 'design-prep-deferred-packs')
    assert spec.kind == 'typer_app'
    assert spec.module == 'di_effect_tooling.repo.task_branch.cli.design_prep.deferred_packs'


def _slice(top_level: str, *paths: str, count: int) -> object:
    return {
        'slice_id': f'design-prep/deferred-post-lts/{top_level}/openspec',
        'disposition': 'deferred_post_lts',
        'top_level': top_level,
        'requires_openspec': top_level == 'openspec',
        'count': count,
        'path_preview': paths,
        'current_lts_actionable': False,
    }
