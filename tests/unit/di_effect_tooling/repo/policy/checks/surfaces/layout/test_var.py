"""Tests for var-layout surface helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.layout.var as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_var_layout_issues_reports_docs_artifact_root_residue(tmp_path: Path) -> None:
    docs_artifacts_root = tmp_path / 'var' / 'artifacts' / 'docs'
    docs_artifacts_root.mkdir(parents=True)
    (docs_artifacts_root / 'html').mkdir()
    (docs_artifacts_root / 'catalog_nav.rst').write_text('catalog\n', encoding='utf-8')
    (docs_artifacts_root / 'reports').mkdir()
    (docs_artifacts_root / 'scratch.md').write_text('# Scratch\n', encoding='utf-8')

    issues = module.collect_var_layout_issues(tmp_path)

    assert issues == ['var/artifacts/docs/reports', 'var/artifacts/docs/scratch.md']


def test_failure_hint_targets_docs_runtime_artifact_root() -> None:
    assert module.render_var_layout_failure_hint(['var/artifacts/docs/scratch.md']) == (
        '`var/artifacts/docs/` is the docs runtime artifact root. Keep its top-level entries '
        'limited to the configured docs runtime files and directories in '
        '`.config/tooling/repo/artifacts.toml`; reports belong under `var/reports/`, cache '
        'entries belong under `var/cache/`, and tracked reviewable projections belong under '
        '`docs/_generated/`'
    )
