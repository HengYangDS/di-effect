"""Tests for docs source-tree structure boundary checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.governance.integrity.structure_boundary as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_structure_boundary_issues_allows_tracked_generated_views(
    tmp_path: Path,
) -> None:
    generated = tmp_path / 'docs' / '_generated'
    generated.mkdir(parents=True)
    (generated / 'all_docs.rst').write_text('All Docs\n========\n', encoding='utf-8')
    archive_series = tmp_path / 'docs' / 'planning' / 'archive' / 'cutover'
    archive_series.mkdir(parents=True)
    (archive_series / 'co-000-cutover-index.md').write_text('# Archive\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == []


def test_collect_structure_boundary_issues_reports_unregistered_top_level_entries(
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs' / 'scratch').mkdir(parents=True)

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == [
        'docs/scratch: docs top-level entry is not registered in '
        '.config/tooling/repo/artifacts.toml docs.layout.top_level_entries.',
        'docs/scratch: empty docs directory; remove it or add owned content.',
    ]


def test_collect_structure_boundary_issues_reports_empty_docs_build_root(
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs' / '_build').mkdir(parents=True)

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert (
        'docs/_build: docs source must not contain build/runtime output roots; materialize '
        'documentation artifacts under var/artifacts/docs/.'
    ) in issues
    assert 'docs/_build: empty docs directory; remove it or add owned content.' in issues


def test_collect_structure_boundary_issues_reports_docs_artifact_residue(
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs' / '_build').mkdir(parents=True)
    (tmp_path / 'docs' / '_build' / 'index.html').write_text('', encoding='utf-8')
    (tmp_path / 'docs' / 'api' / '_autosummary').mkdir(parents=True)
    (tmp_path / 'docs' / 'api' / '_autosummary' / 'api.rst').write_text('', encoding='utf-8')
    (tmp_path / 'docs' / '_generated').mkdir(parents=True)
    (tmp_path / 'docs' / '_generated' / 'catalog_nav.rst').write_text('', encoding='utf-8')
    (tmp_path / 'docs' / '_generated' / 'catalog.host.md').write_text('', encoding='utf-8')
    (tmp_path / 'docs' / '_generated' / 'catalog.json').write_text('{}\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert any(issue.startswith('docs/_build:') for issue in issues)
    assert any(issue.startswith('docs/api/_autosummary:') for issue in issues)
    assert any(issue.startswith('docs/_generated/catalog_nav.rst:') for issue in issues)
    assert any(issue.startswith('docs/_generated/catalog.host.md:') for issue in issues)
    assert any(issue.startswith('docs/_generated/catalog.json:') for issue in issues)


def test_collect_structure_boundary_issues_reports_unregistered_meta_surfaces(
    tmp_path: Path,
) -> None:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (meta / 'scratch.json').write_text('{}\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == [
        'docs/_meta/scratch.json: unregistered docs metadata surface; classify it under '
        'docs.meta.control_files or docs.meta.generated_projection_files in '
        '.config/tooling/repo/artifacts.toml.'
    ]


def test_collect_structure_boundary_issues_reports_unregistered_generated_views(
    tmp_path: Path,
) -> None:
    generated = tmp_path / 'docs' / '_generated'
    generated.mkdir(parents=True)
    (generated / 'ad_hoc.md').write_text('# Ad hoc\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == [
        'docs/_generated/ad_hoc.md: unregistered docs generated view; register reviewable '
        'generated outputs in .config/tooling/repo/artifacts.toml or materialize runtime helper '
        'output under var/artifacts/docs/.'
    ]


def test_collect_structure_boundary_issues_reports_empty_dirs_and_placeholders(
    tmp_path: Path,
) -> None:
    (tmp_path / 'docs' / 'planning' / 'empty').mkdir(parents=True)
    keep_dir = tmp_path / 'docs' / 'guides'
    keep_dir.mkdir(parents=True)
    (keep_dir / '.gitkeep').write_text('', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert 'docs/planning/empty: empty docs directory; remove it or add owned content.' in issues
    assert (
        'docs/guides/.gitkeep: placeholder files must not preserve empty docs directories.'
        in issues
    )


def test_collect_structure_boundary_issues_reports_flat_archive_root_files(
    tmp_path: Path,
) -> None:
    archive_root = tmp_path / 'docs' / 'guides' / 'reference' / 'archive'
    archive_root.mkdir(parents=True)
    (archive_root / 'control-plane-baseline.md').write_text('# Demo\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == [
        'docs/guides/reference/archive/control-plane-baseline.md: archive records must live under '
        'a series directory, not directly under docs/guides/reference/archive/.'
    ]


def test_collect_structure_boundary_issues_reports_flat_planning_archive_root_files(
    tmp_path: Path,
) -> None:
    archive_root = tmp_path / 'docs' / 'planning' / 'archive'
    archive_root.mkdir(parents=True)
    (archive_root / 'co-012-root-file.md').write_text('# Demo\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == [
        'docs/planning/archive/co-012-root-file.md: archive records must live under a series '
        'directory, not directly under docs/planning/archive/.'
    ]


def test_collect_structure_boundary_issues_reports_planning_archive_filename_shape(
    tmp_path: Path,
) -> None:
    archive_series = tmp_path / 'docs' / 'planning' / 'archive' / 'cutover'
    archive_series.mkdir(parents=True)
    (archive_series / '07-enterprise-agentic-master-execution-plan.md').write_text(
        '# Demo\n',
        encoding='utf-8',
    )

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == [
        'docs/planning/archive/cutover/07-enterprise-agentic-master-execution-plan.md: planning '
        'archive record filenames must use <prefix>-<nnn>-<slug>.md with a lowercase prefix and '
        'three-digit sequence.'
    ]


def test_collect_structure_boundary_issues_allows_archive_root_index_files(
    tmp_path: Path,
) -> None:
    archive_root = tmp_path / 'docs' / 'studies' / 'archive'
    archive_root.mkdir(parents=True)
    (archive_root / 'README.md').write_text('# Archive\n', encoding='utf-8')

    issues = module.collect_structure_boundary_issues(tmp_path)

    assert issues == []
