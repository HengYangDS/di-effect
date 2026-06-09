"""Tests for artifacts policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.artifacts.policy as artifacts_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert artifacts_policy.VAR_POLICY.canonical_dirs == (
        'artifacts',
        'benchmarks',
        'cache',
        'data',
        'evidence',
        'reports',
        'system',
        'tools',
        'tmp',
        'venvs',
    )
    assert artifacts_policy.VAR_POLICY.artifact_class_dirs == (
        'artifacts',
        'benchmarks',
        'cache',
        'data',
        'evidence',
        'reports',
        'tmp',
        'venvs',
    )
    assert artifacts_policy.VAR_POLICY.runtime_subject_dirs == ('system', 'tools')
    assert artifacts_policy.VAR_POLICY.top_level_groups['artifacts'] == 'artifact_classes'
    assert artifacts_policy.VAR_POLICY.top_level_groups['system'] == 'runtime_subject_projections'
    assert artifacts_policy.VAR_POLICY.group_order == (
        'artifact_classes',
        'runtime_subject_projections',
    )
    assert 'coordination' in artifacts_policy.VAR_POLICY.artifact_subdirs
    assert 'packages' in artifacts_policy.VAR_POLICY.artifact_subdirs
    assert artifacts_policy.VAR_POLICY.report_root_files == ()
    assert artifacts_policy.VAR_POLICY.report_singleton_files == ('system/cli_plugins.json',)
    assert 'quality' in artifacts_policy.VAR_POLICY.report_subdirs
    assert artifacts_policy.VAR_POLICY.evidence_root_files == ('latest.json',)
    assert 'ci' in artifacts_policy.VAR_POLICY.tools_subdirs
    assert 'control_plane' in artifacts_policy.VAR_POLICY.tools_subdirs
    assert 'mcp' in artifacts_policy.VAR_POLICY.tools_subdirs
    assert 'agents' not in artifacts_policy.VAR_POLICY.tools_subdirs
    assert '.config/**/__pycache__' in artifacts_policy.REPO_POLICY.cache_patterns
    assert 'tools/airflow/logs' in artifacts_policy.TOOLS_POLICY.state_patterns
    assert artifacts_policy.TOOLS_POLICY.cache_patterns == ('tools/**/__pycache__',)
    assert artifacts_policy.DOCS_POLICY.source_root == 'docs'
    assert artifacts_policy.DOCS_POLICY.runtime_artifacts_root == 'var/artifacts/docs'
    assert 'docs/README.md' in artifacts_policy.DOCS_POLICY.top_level_entries
    assert 'docs/_build' in artifacts_policy.DOCS_POLICY.forbidden_source_roots
    assert 'docs/_meta/registry.toml' in artifacts_policy.DOCS_POLICY.meta_control_files
    assert 'docs/_meta/catalog.json' in artifacts_policy.DOCS_POLICY.meta_generated_projection_files
    assert artifacts_policy.DOCS_POLICY.archive_roots[0].path == 'docs/planning/archive'
    assert artifacts_policy.DOCS_POLICY.archive_roots[1].path == 'docs/guides/reference/archive'
    assert 'docs/_generated/all_docs.rst' in artifacts_policy.DOCS_POLICY.generated_reviewable_files
    assert artifacts_policy.DOCS_POLICY.generated_views_root == 'docs/_generated'
    assert artifacts_policy.DOCS_POLICY.placeholder_names == ('.gitkeep',)
    assert artifacts_policy.DOCS_POLICY.runtime_artifact_root_files == (
        'catalog_nav.rst',
        'guidelines_full.md',
    )
    assert 'html' in artifacts_policy.DOCS_POLICY.runtime_artifact_root_dirs
    assert 'var/reports/docos' in artifacts_policy.DOCS_POLICY.runtime_report_roots
    assert artifacts_policy.DOCS_POLICY.runtime_cache_root == 'var/cache/docs'
    assert artifacts_policy.DOCS_POLICY.runtime_helper_output_by_residue == {
        'docs/_generated/catalog_nav.rst': 'var/artifacts/docs/catalog_nav.rst'
    }


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'artifacts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '[var]\ncanonical_dirs = ["reports", "system"]\nartifact_subdirs = ["registry"]\n\n[var.top_level]\ngroup_order = ["artifact_classes", "runtime_subject_projections"]\n\n[var.top_level.artifact_classes]\nsummary = "Artifacts first."\nadmission = "Prefer report-style outputs here."\nentries = ["reports"]\n\n[var.top_level.runtime_subject_projections]\nsummary = "Subject runtime roots."\nadmission = "Keep only live subject state here."\nentries = ["system"]\n\n[var.reports]\nroot_files = ["summary.json"]\nsubdirs = ["quality"]\nsingleton_files = ["quality/summary.md"]\n\n[var.evidence]\nroot_files = ["latest.json"]\n\n[var.tools]\nsubdirs = ["mcp"]\n\n[repo]\ncache_patterns = ["packages/**/__pycache__"]\n\n[tools]\nstate_patterns = ["tools/x/state"]\ncache_patterns = ["tools/x/cache"]\n\n[docs.source_boundary]\nsource_root = "docs-custom"\nruntime_artifacts_root = "var/artifacts/docs-custom"\nforbidden_source_roots = ["docs-custom/_build"]\nplaceholder_names = [".keep"]\n\n[docs.layout]\ntop_level_entries = ["docs-custom/README.md", "docs-custom/_generated", "docs-custom/_meta"]\n\n[docs.meta]\ncontrol_files = ["docs-custom/_meta/registry.toml"]\ngenerated_projection_files = ["docs-custom/_meta/catalog.json"]\n\n[docs.generated_views]\nroot = "docs-custom/_generated"\nreviewable_files = ["docs-custom/_generated/all_docs.rst"]\nruntime_helper_outputs = [{ residue_path = "docs-custom/_generated/catalog_nav.rst", output_path = "var/artifacts/docs-custom/catalog_nav.rst" }]\n\n[[docs.archive_roots]]\npath = "docs-custom/planning/archive"\nallowed_root_files = ["README.md"]\n\n[docs.runtime_artifacts]\nroot = "var/artifacts/docs-custom"\nroot_files = ["catalog_nav.rst"]\nroot_dirs = ["html"]\nreport_roots = ["var/reports/docs"]\ncache_root = "var/cache/docs-custom"'
        '\n',
    )
    monkeypatch.setenv('DI_EFFECT_ARTIFACT_POLICY_PATH', str(policy_path))
    module = importlib.reload(artifacts_policy)
    try:
        assert module.VAR_POLICY.canonical_dirs == ('reports', 'system')
        assert module.VAR_POLICY.artifact_class_dirs == ('reports',)
        assert module.VAR_POLICY.runtime_subject_dirs == ('system',)
        assert module.VAR_POLICY.artifact_subdirs == ('registry',)
        assert module.VAR_POLICY.group_summaries == {
            'artifact_classes': 'Artifacts first.',
            'runtime_subject_projections': 'Subject runtime roots.',
        }
        assert module.VAR_POLICY.group_admission_rules == {
            'artifact_classes': 'Prefer report-style outputs here.',
            'runtime_subject_projections': 'Keep only live subject state here.',
        }
        assert module.VAR_POLICY.report_root_files == ('summary.json',)
        assert module.VAR_POLICY.report_singleton_files == ('quality/summary.md',)
        assert module.VAR_POLICY.report_subdirs == ('quality',)
        assert module.VAR_POLICY.evidence_root_files == ('latest.json',)
        assert module.VAR_POLICY.tools_subdirs == ('mcp',)
        assert module.REPO_POLICY.cache_patterns == ('packages/**/__pycache__',)
        assert module.TOOLS_POLICY.state_patterns == ('tools/x/state',)
        assert module.TOOLS_POLICY.cache_patterns == ('tools/x/cache',)
        assert module.DOCS_POLICY.source_root == 'docs-custom'
        assert module.DOCS_POLICY.runtime_artifacts_root == 'var/artifacts/docs-custom'
        assert module.DOCS_POLICY.top_level_entries == (
            'docs-custom/README.md',
            'docs-custom/_generated',
            'docs-custom/_meta',
        )
        assert module.DOCS_POLICY.forbidden_source_roots == ('docs-custom/_build',)
        assert module.DOCS_POLICY.meta_control_files == ('docs-custom/_meta/registry.toml',)
        assert module.DOCS_POLICY.meta_generated_projection_files == (
            'docs-custom/_meta/catalog.json',
        )
        assert module.DOCS_POLICY.archive_roots[0].path == 'docs-custom/planning/archive'
        assert module.DOCS_POLICY.archive_roots[0].allowed_root_files == ('README.md',)
        assert module.DOCS_POLICY.generated_views_root == 'docs-custom/_generated'
        assert module.DOCS_POLICY.generated_reviewable_files == (
            'docs-custom/_generated/all_docs.rst',
        )
        assert module.DOCS_POLICY.placeholder_names == ('.keep',)
        assert module.DOCS_POLICY.runtime_artifact_root_files == ('catalog_nav.rst',)
        assert module.DOCS_POLICY.runtime_artifact_root_dirs == ('html',)
        assert module.DOCS_POLICY.runtime_report_roots == ('var/reports/docs',)
        assert module.DOCS_POLICY.runtime_cache_root == 'var/cache/docs-custom'
        assert module.DOCS_POLICY.runtime_helper_output_by_residue == {
            'docs-custom/_generated/catalog_nav.rst': 'var/artifacts/docs-custom/catalog_nav.rst'
        }
    finally:
        monkeypatch.delenv('DI_EFFECT_ARTIFACT_POLICY_PATH', raising=False)
        importlib.reload(module)
