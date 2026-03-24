"""Tests for di_effect_tooling.repo.openspec_archive_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.openspec_archive_layout import apply_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_layout import collect_legacy_flat_archive_files
from di_effect_tooling.repo.openspec_archive_layout import plan_legacy_archive_normalization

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
