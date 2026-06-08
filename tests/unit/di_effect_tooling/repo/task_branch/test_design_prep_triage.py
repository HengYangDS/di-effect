"""Tests for design-prep semantic triage report."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.design_prep.triage as module

# ============================================================================
# Tests
# ============================================================================


def test_design_prep_triage_groups_open_entries_by_semantic_category(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _terminal_payload(
        tmp_path,
        entries=(
            _entry('.config/tooling/repo/work_tracking.toml', 'queued_design_fact'),
            _entry('rules/agents/agents.md', 'queued_design_fact'),
            _entry(
                'skills/di-effect-control-plane-task-coordination/SKILL.md', 'queued_design_fact'
            ),
            _entry('openspec/specs/control-plane-coordination/spec.md', 'queued_design_fact'),
            _entry('docs/decisions/adr/accepted/adr-001-immutability.md', 'queued_design_fact'),
            _entry('docs/architecture/framework-overview.md', 'queued_design_fact'),
            _entry('docs/operations/blueprint/bp-001.md', 'queued_design_fact'),
            _entry('docs/guides/usage/basic-usage.md', 'queued_design_fact'),
            _entry('docs/planning/README.md', 'queued_design_fact'),
            _entry(
                'packages/di-effect-cli/src/di_effect_cli/agents/cli.py', 'queued_epoch_candidate'
            ),
            _entry(
                'packages/di-effect-tooling/src/di_effect_tooling/docos/catalog.py',
                'queued_epoch_candidate',
            ),
            _entry(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/shared.py',
                'queued_epoch_candidate',
            ),
            _entry('tests/unit/test_example.py', 'queued_epoch_candidate'),
            _entry('docs/_generated/quality_tooling_inventory.md', 'closed_rejected'),
            _entry('README.md', 'deferred_post_lts'),
        ),
    )
    monkeypatch.setattr(
        module, 'build_design_prep_terminal_account', lambda *_args, **_kwargs: terminal
    )

    payload = module.build_design_prep_triage_report(tmp_path, max_paths_per_bucket=1)

    buckets = {item['bucket_id']: item for item in payload['buckets']}
    assert payload['entry_count'] == 14
    assert payload['category_counts']['config_policy'] == 1
    assert payload['category_counts']['post_lts_deferred'] == 1
    assert payload['category_counts']['planning_doc'] == 1
    assert 'generated_projection' not in payload['category_counts']
    assert buckets['design-prep-triage/config-policy/open/config']['recommended_action'] == (
        'open_config_policy_slice'
    )
    assert buckets['design-prep-triage/decision-record/open/docs']['path_preview'] == (
        'docs/decisions/adr/accepted/adr-001-immutability.md',
    )
    assert payload['recommended_bucket_ids'][0] == 'design-prep-triage/config-policy/open/config'
    assert payload['policy']['mutates_design_prep'] is False


def test_design_prep_triage_can_include_closed_generated_projection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    terminal = _terminal_payload(
        tmp_path,
        entries=(
            _entry('docs/_generated/quality_tooling_inventory.md', 'closed_rejected'),
            _entry('docs/api/di_effect_tooling.rst', 'closed_rejected'),
            _entry(
                'packages/di-effect-tooling/src/di_effect_tooling/repo/task_execution.py',
                'closed_absorbed',
            ),
        ),
    )
    monkeypatch.setattr(
        module, 'build_design_prep_terminal_account', lambda *_args, **_kwargs: terminal
    )

    payload = module.build_design_prep_triage_report(tmp_path, include_closed=True)

    assert payload['entry_count'] == 3
    assert payload['category_counts']['generated_projection'] == 2
    assert payload['category_counts']['package_work_tracking_surface'] == 1
    assert payload['buckets'][0]['disposition_group'] == 'closed'


def _terminal_payload(tmp_path: Path, *, entries: object) -> object:
    return {
        'schema_version': 'di-effect.design-prep-terminal-account.v1',
        'primary_root': tmp_path.as_posix(),
        'design_prep_root': (tmp_path / 'design-prep').as_posix(),
        'design_prep_branch': 'task/kernel-convergence-design-prep',
        'accounted_entry_count': len(entries),
        'entries': entries,
    }


def _entry(path: str, disposition: str) -> object:
    return {
        'path': path,
        'disposition': disposition,
        'classification': disposition,
        'top_level': path.split('/', 1)[0],
        'status_kind': 'modified',
        'requires_openspec': path.startswith(('packages/', 'tests/', '.config/', 'rules/')),
    }
