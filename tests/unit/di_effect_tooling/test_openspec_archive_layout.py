"""Tests for di_effect_tooling.repo.openspec_archive_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_archive_layout as module
from di_effect_tooling.repo._openspec_archive_common import LEGACY_ARCHIVE_CONTROL_NAMES
from di_effect_tooling.repo._openspec_archive_common import OPENSPEC_ARCHIVE_ROOT
from di_effect_tooling.repo.openspec_archive_cleanup import apply_archive_cleanup
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_bucket_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_change_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_snapshot
from di_effect_tooling.repo.openspec_archive_inventory import collect_canonical_archive_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_archive_redirect_files
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_flat_archive_files
from di_effect_tooling.repo.openspec_archive_inventory import collect_noncanonical_archive_dirs
from di_effect_tooling.repo.openspec_archive_migration import apply_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_migration import plan_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_migration import render_legacy_archive_redirect
from di_effect_tooling.repo.openspec_archive_references import plan_archive_reference_sync
from di_effect_tooling.repo.openspec_archive_renames import apply_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_renames import plan_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_tasks import plan_legacy_archive_tasks_sync
from di_effect_tooling.repo.openspec_archive_tasks import render_legacy_archive_tasks

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


def _snapshot(archive_root: Path):
    return collect_archive_snapshot(archive_root)


# ============================================================================
# Tests
# ============================================================================


def test_compatibility_exports_are_static_reexports():
    assert module.__dir__() == module.__all__
    assert module.LEGACY_ARCHIVE_CONTROL_NAMES is LEGACY_ARCHIVE_CONTROL_NAMES
    assert module.OPENSPEC_ARCHIVE_ROOT == OPENSPEC_ARCHIVE_ROOT
    assert module.apply_archive_cleanup is apply_archive_cleanup
    assert module.apply_legacy_archive_normalization is apply_legacy_archive_normalization
    assert module.apply_noncanonical_archive_renames is apply_noncanonical_archive_renames
    assert module.collect_archive_bucket_dirs is collect_archive_bucket_dirs
    assert module.collect_archive_change_dirs is collect_archive_change_dirs
    assert module.collect_canonical_archive_dirs is collect_canonical_archive_dirs
    assert module.collect_legacy_archive_redirect_files is collect_legacy_archive_redirect_files
    assert module.collect_legacy_flat_archive_files is collect_legacy_flat_archive_files
    assert module.collect_noncanonical_archive_dirs is collect_noncanonical_archive_dirs
    assert module.plan_archive_reference_sync is plan_archive_reference_sync
    assert module.plan_legacy_archive_normalization is plan_legacy_archive_normalization
    assert module.plan_legacy_archive_tasks_sync is plan_legacy_archive_tasks_sync
    assert module.plan_noncanonical_archive_renames is plan_noncanonical_archive_renames
    assert module.render_legacy_archive_redirect is render_legacy_archive_redirect
    assert module.render_legacy_archive_tasks is render_legacy_archive_tasks


def test_collect_legacy_flat_archive_files_only_returns_bucket_flat_markdown(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    flat_path = archive_root / '2026-03' / '2026-03-20-demo.md'
    _write(flat_path, '# legacy\n')
    _write(archive_root / 'README.md', '# archive\n')
    _write(archive_root / '2026-03' / 'demo' / 'proposal.md', '# canonical\n')
    _write(archive_root / 'e2e-demo' / 'proposal.md', '# canonical-root-folder\n')

    files = collect_legacy_flat_archive_files(archive_root)

    assert files == [flat_path]


def test_plan_legacy_archive_normalization_uses_frontmatter_date(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    flat_path = archive_root / '2026-03' / '2026-03-20-demo.md'
    _write(
        flat_path,
        '\n'.join(
            [
                '---',
                'date: 2026-03-20',
                'summary: demo',
                '---',
                '',
                '# Demo',
            ]
        )
        + '\n',
    )

    plans, skipped = plan_legacy_archive_normalization(_snapshot(archive_root))

    assert skipped == []
    assert len(plans) == 1
    assert plans[0]['created'] == '2026-03-20'
    assert Path(plans[0]['proposal_path']).relative_to(archive_root).as_posix() == (
        '2026-03-20-demo/proposal.md'
    )


def test_apply_legacy_archive_normalization_creates_folder_and_redirect(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    flat_path = archive_root / '2026-03' / '2026-03-20-demo.md'
    _write(
        flat_path,
        '\n'.join(
            [
                '---',
                'date: 2026-03-20',
                '---',
                '',
                '# Demo',
                '',
                'legacy content',
            ]
        )
        + '\n',
    )
    plans, skipped = plan_legacy_archive_normalization(_snapshot(archive_root))

    actions = apply_legacy_archive_normalization(plans)

    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    metadata_path = archive_root / '2026-03-20-demo' / '.openspec.yaml'
    redirect_text = flat_path.read_text(encoding='utf-8')
    assert skipped == []
    assert len(actions) == 1
    assert proposal_path.read_text(encoding='utf-8').startswith('---\n')
    assert 'created: 2026-03-20' in metadata_path.read_text(encoding='utf-8')
    assert 'Legacy Archive Redirect' in redirect_text
    assert 'openspec/changes/archive/2026-03-20-demo/proposal.md' in redirect_text


def test_plan_legacy_archive_normalization_ignores_compat_redirects(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    flat_path = archive_root / '2026-03' / '2026-03-20-demo.md'
    _write(
        flat_path,
        '\n'.join(
            [
                '---',
                'date: 2026-03-20',
                '---',
                '',
                '# Demo',
            ]
        )
        + '\n',
    )

    plans, _skipped = plan_legacy_archive_normalization(_snapshot(archive_root))
    apply_legacy_archive_normalization(plans)

    repeat_plans, repeat_skipped = plan_legacy_archive_normalization(_snapshot(archive_root))

    assert repeat_plans == []
    assert repeat_skipped == []


def test_collect_legacy_archive_redirect_files_returns_bucket_redirects(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    redirect_path = archive_root / '2026-03' / '2026-03-20-demo.md'
    _write(
        redirect_path,
        '# Legacy Archive Redirect\n',
    )

    redirects = collect_legacy_archive_redirect_files(archive_root)

    assert redirects == [redirect_path]


def test_plan_legacy_archive_tasks_sync_detects_missing_tasks(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(proposal_path, '# Demo Change\n')
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')

    plans = plan_legacy_archive_tasks_sync(_snapshot(archive_root))

    assert len(plans) == 1
    assert plans[0]['mode'] == 'materialize'
    assert Path(plans[0]['tasks_path']).relative_to(archive_root).as_posix() == (
        '2026-03-20-demo/tasks.md'
    )
    assert plans[0]['title'] == 'Demo Change'


def test_plan_legacy_archive_tasks_sync_detects_incomplete_archived_tasks(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    change_root = archive_root / '2026-03-20-demo'
    _write(change_root / 'proposal.md', '# Demo Change\n')
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\n')
    _write(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/2 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Validation',
                '',
                '- [x] 1.1 Demo',
                '- [ ] 1.2 Verify cleanup',
            ]
        )
        + '\n',
    )

    plans = plan_legacy_archive_tasks_sync(_snapshot(archive_root))

    assert len(plans) == 1
    assert plans[0]['mode'] == 'sync-status'
    assert Path(plans[0]['tasks_path']).relative_to(archive_root).as_posix() == (
        '2026-03-20-demo/tasks.md'
    )


def test_apply_archive_cleanup_preserves_canonical_completed_work_separator(
    tmp_path: Path,
):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    change_root = archive_root / '2026-03-20-demo'
    _write(change_root / 'proposal.md', '# Demo Change\n')
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\n')
    _write(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 2/2 completed',
                '- Last Updated: 2026-03-24',
                '- Historical Note: normalized archive',
                '',
                '---',
                '',
                '## Completed Work',
                '',
                '- [x] 1.1 Demo',
                '- [x] 1.2 Verify cleanup',
            ]
        )
        + '\n',
    )

    actions = apply_archive_cleanup(archive_root)

    tasks_text = (change_root / 'tasks.md').read_text(encoding='utf-8')
    assert actions == []
    assert plan_legacy_archive_tasks_sync(_snapshot(archive_root)) == []
    assert '\n- Historical Note: normalized archive\n\n---\n\n## Completed Work\n' in tasks_text


def test_apply_archive_cleanup_dedupes_completed_work_heading(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    change_root = archive_root / '2026-03-20-demo'
    _write(change_root / 'proposal.md', '# Demo Change\n')
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\n')
    _write(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '---',
                '',
                '## Completed Work',
                '',
                '## Completed Work',
                '',
                '- [x] 1.1 Demo',
            ]
        )
        + '\n',
    )

    apply_archive_cleanup(archive_root)

    tasks_text = (change_root / 'tasks.md').read_text(encoding='utf-8')
    assert tasks_text.count('## Completed Work') == 1
    assert plan_legacy_archive_tasks_sync(_snapshot(archive_root)) == []


def test_apply_archive_cleanup_normalizes_legacy_underscore_separators(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    change_root = archive_root / '2026-03-20-demo'
    _write(change_root / 'proposal.md', '# Demo Change\n')
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\n')
    _write(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '______________________________________________________________________',
                '',
                '## Completed Work',
                '',
                '______________________________________________________________________',
                '',
                '- [x] 1.1 Demo',
            ]
        )
        + '\n',
    )

    apply_archive_cleanup(archive_root)

    tasks_text = (change_root / 'tasks.md').read_text(encoding='utf-8')
    assert tasks_text.count('## Completed Work') == 1
    assert (
        '______________________________________________________________________' not in tasks_text
    )
    assert '\n---\n\n## Completed Work\n\n- [x] 1.1 Demo\n' in tasks_text
    assert plan_legacy_archive_tasks_sync(_snapshot(archive_root)) == []


def test_collect_noncanonical_archive_dirs_detects_root_level_residue(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    canonical = archive_root / '2026-03-20-demo'
    legacy = archive_root / 'e2e-demo-20260320-01'
    canonical.mkdir(parents=True)
    legacy.mkdir(parents=True)

    issues = collect_noncanonical_archive_dirs(archive_root)

    assert issues == [legacy]


def test_plan_archive_reference_sync_detects_legacy_archive_paths(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(
        proposal_path,
        '\n'.join(
            [
                'spec: openspec/specs/active/0005-quality-tooling-baseline.md',
                'decision: openspec/decisions/active/0004-architecture-checks-python.md',
                'change: openspec/changes/active/2026-03-19-demo.md',
            ]
        )
        + '\n',
    )
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')
    _write(
        archive_root / '2026-03-19-demo' / '.openspec.yaml',
        'schema: spec-driven\n',
    )

    plans = plan_archive_reference_sync(_snapshot(archive_root))

    assert len(plans) == 1
    assert plans[0]['path'].endswith('2026-03-20-demo/proposal.md')
    assert 'openspec/specs/README.md#quality-oriented' in plans[0]['content']
    assert 'docs/dec/accepted/dec-004-architecture-checks-python.md' in plans[0]['content']
    assert 'openspec/changes/archive/2026-03-19-demo/' in plans[0]['content']


def test_plan_archive_reference_sync_dedupes_self_supersedes_after_path_rewrite(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(
        proposal_path,
        '\n'.join(
            [
                '# Demo Change',
                '',
                '## Spec Delta',
                '',
                '- `openspec/specs/active/0003-architecture-tooling-likec4.md`',
                '- Supersedes `openspec/specs/active/0002-architecture-tooling-structurizr.md`',
                '- Supersedes `docs/dec/accepted/dec-002-architecture-tooling-structurizr.md`',
            ]
        )
        + '\n',
    )
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')

    plans = plan_archive_reference_sync(_snapshot(archive_root))

    assert len(plans) == 1
    content = plans[0]['content']
    assert content.count('openspec/specs/README.md#architecture-oriented') == 1
    assert '- Supersedes `docs/dec/accepted/dec-002-architecture-tooling-structurizr.md`' in content


def test_plan_archive_reference_sync_preserves_nested_spec_delta_bullets(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(
        proposal_path,
        '\n'.join(
            [
                '# Demo Change',
                '',
                '## Spec Delta',
                '',
                '- Refactor opportunity items now include:',
                '  - `utility`',
                '  - `utility_score`',
                '  - `selected_by`',
                '  - `selection_trace`',
            ]
        )
        + '\n',
    )
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')

    plans = plan_archive_reference_sync(_snapshot(archive_root))

    assert plans == []


def test_plan_archive_reference_sync_rewrites_repo_root_relative_links_for_archived_changes(
    tmp_path: Path,
):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(
        proposal_path,
        '\n'.join(
            [
                '# Demo Change',
                '',
                '- [`scripts/README.md`](../../../scripts/README.md)',
                '- [`Live Spec`](../../../openspec/specs/change-lifecycle/spec.md)',
                '- [`Local Delta`](specs/change-lifecycle/spec.md)',
            ]
        )
        + '\n',
    )
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')
    _write(tmp_path / 'scripts' / 'README.md', '# Scripts\n')
    _write(tmp_path / 'openspec' / 'specs' / 'change-lifecycle' / 'spec.md', '# Live Spec\n')

    plans = plan_archive_reference_sync(_snapshot(archive_root))

    assert len(plans) == 1
    content = plans[0]['content']
    assert '](../../../../scripts/README.md)' in content
    assert '](../../../../openspec/specs/change-lifecycle/spec.md)' in content
    assert '](specs/change-lifecycle/spec.md)' in content


def test_plan_archive_reference_sync_preserves_already_archived_repo_root_relative_links(
    tmp_path: Path,
):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(
        proposal_path,
        '\n'.join(
            [
                '# Demo Change',
                '',
                '- [`scripts/README.md`](../../../../scripts/README.md)',
                '- [`Live Spec`](../../../../openspec/specs/change-lifecycle/spec.md)',
            ]
        )
        + '\n',
    )
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')

    plans = plan_archive_reference_sync(_snapshot(archive_root))

    assert plans == []


def test_plan_archive_reference_sync_preserves_valid_openspec_root_relative_links(
    tmp_path: Path,
):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    proposal_path = archive_root / '2026-03-20-demo' / 'proposal.md'
    _write(
        proposal_path,
        '\n'.join(
            [
                '# Demo Change',
                '',
                '- [openspec/specs/](../../../specs)',
                '- [openspec/config.yaml](../../../config.yaml)',
                '- [openspec/schemas/template.md](../../../schemas/di-effect-spec-driven/templates/proposal.md)',
            ]
        )
        + '\n',
    )
    _write(archive_root / '2026-03-20-demo' / '.openspec.yaml', 'schema: spec-driven\n')
    _write(tmp_path / 'openspec' / 'config.yaml', 'schema: spec-driven\n')
    _write(tmp_path / 'openspec' / 'specs' / 'README.md', '# Specs\n')
    _write(
        tmp_path / 'openspec' / 'schemas' / 'di-effect-spec-driven' / 'templates' / 'proposal.md',
        '# Proposal Template\n',
    )

    plans = plan_archive_reference_sync(_snapshot(archive_root))

    assert plans == []


def test_apply_archive_cleanup_syncs_existing_archive_status(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    change_root = archive_root / '2026-03-20-demo'
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\n')
    _write(change_root / 'proposal.md', '# Demo Change\n')
    _write(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: implemented',
                '- Progress: 1/1 completed',
                '',
                '- [x] 1.1 Demo',
            ]
        )
        + '\n',
    )

    actions = apply_archive_cleanup(archive_root)

    tasks_text = (change_root / 'tasks.md').read_text(encoding='utf-8')
    assert 'State: archived' in tasks_text
    assert 'Progress: 1/1 completed' in tasks_text
    assert '## Completed Work' in tasks_text
    assert '\n---\n\n## Completed Work\n' in tasks_text
    assert any('SYNC_STATUS' in action for action in actions)


def test_apply_archive_cleanup_marks_archived_tasks_complete(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    change_root = archive_root / '2026-03-20-demo'
    _write(change_root / '.openspec.yaml', 'schema: spec-driven\n')
    _write(change_root / 'proposal.md', '# Demo Change\n')
    _write(
        change_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Demo Change',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/2 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## 1. Validation',
                '',
                '- [x] 1.1 Demo',
                '- [ ] 1.2 Verify cleanup',
            ]
        )
        + '\n',
    )

    actions = apply_archive_cleanup(archive_root)

    tasks_text = (change_root / 'tasks.md').read_text(encoding='utf-8')
    assert 'State: archived' in tasks_text
    assert 'Progress: 2/2 completed' in tasks_text
    assert '- [x] 1.1 Demo' in tasks_text
    assert '- [x] 1.2 Verify cleanup' in tasks_text
    assert any('SYNC_STATUS' in action for action in actions)


def test_apply_archive_cleanup_materializes_tasks_and_prunes_redirects(tmp_path: Path):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    flat_path = archive_root / '2026-03' / '2026-03-20-demo.md'
    _write(
        flat_path,
        '\n'.join(
            [
                '---',
                'date: 2026-03-20',
                '---',
                '',
                '# Demo Change',
                '',
                'legacy content',
            ]
        )
        + '\n',
    )

    plans, skipped = plan_legacy_archive_normalization(_snapshot(archive_root))
    assert skipped == []
    apply_legacy_archive_normalization(plans)

    actions = apply_archive_cleanup(archive_root)

    canonical_root = archive_root / '2026-03-20-demo'
    tasks_path = canonical_root / 'tasks.md'
    assert tasks_path.is_file()
    tasks_text = tasks_path.read_text(encoding='utf-8')
    assert 'State: archived' in tasks_text
    assert 'Progress: 6/6 completed' in tasks_text
    assert not flat_path.exists()
    assert not (archive_root / '2026-03').exists()
    assert any('MATERIALIZE' in action for action in actions)
    assert any('REMOVE' in action for action in actions)
    assert any('RMDIR' in action for action in actions)


def test_apply_archive_cleanup_renames_noncanonical_archive_dir_and_rewrites_self_path(
    tmp_path: Path,
):
    archive_root = tmp_path / 'openspec' / 'changes' / 'archive'
    legacy_root = archive_root / 'e2e-demo-20260320-01'
    _write(legacy_root / '.openspec.yaml', 'schema: spec-driven\ncreated: 2026-03-20\n')
    _write(
        legacy_root / 'proposal.md',
        '\n'.join(
            [
                '# Proposal',
                '',
                'See `openspec/changes/archive/e2e-demo-20260320-01/` for demo artifacts.',
            ]
        )
        + '\n',
    )
    _write(
        legacy_root / 'tasks.md',
        '\n'.join(
            [
                '# Tasks: Proposal',
                '',
                '## Status',
                '',
                '- State: archived',
                '- Progress: 1/1 completed',
                '- Last Updated: 2026-03-24',
                '',
                '## Completed Work',
                '',
                '- [x] 1.1 Demo',
            ]
        )
        + '\n',
    )

    actions = apply_archive_cleanup(archive_root)

    canonical_root = archive_root / '2026-03-20-e2e-demo-01'
    assert canonical_root.is_dir()
    assert not legacy_root.exists()
    proposal_text = (canonical_root / 'proposal.md').read_text(encoding='utf-8')
    assert 'openspec/changes/archive/2026-03-20-e2e-demo-01/' in proposal_text
    assert any(action.startswith('RENAME ') for action in actions)
