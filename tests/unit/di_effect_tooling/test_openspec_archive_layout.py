"""Tests for di_effect_tooling.repo.openspec_archive_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_archive_layout import apply_archive_cleanup
from di_effect_tooling.repo.openspec_archive_layout import apply_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_layout import collect_legacy_archive_redirect_files
from di_effect_tooling.repo.openspec_archive_layout import collect_legacy_flat_archive_files
from di_effect_tooling.repo.openspec_archive_layout import plan_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_layout import plan_legacy_archive_tasks_sync

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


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

    plans, skipped = plan_legacy_archive_normalization(archive_root)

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
    plans, skipped = plan_legacy_archive_normalization(archive_root)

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

    plans, _skipped = plan_legacy_archive_normalization(archive_root)
    apply_legacy_archive_normalization(plans)

    repeat_plans, repeat_skipped = plan_legacy_archive_normalization(archive_root)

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

    plans = plan_legacy_archive_tasks_sync(archive_root)

    assert len(plans) == 1
    assert Path(plans[0]['tasks_path']).relative_to(archive_root).as_posix() == (
        '2026-03-20-demo/tasks.md'
    )
    assert plans[0]['title'] == 'Demo Change'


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

    plans, skipped = plan_legacy_archive_normalization(archive_root)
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
