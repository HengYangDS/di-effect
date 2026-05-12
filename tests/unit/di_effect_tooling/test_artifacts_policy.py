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


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'artifacts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[var]',
                'canonical_dirs = ["reports", "system"]',
                'artifact_subdirs = ["registry"]',
                '',
                '[var.top_level]',
                'group_order = ["artifact_classes", "runtime_subject_projections"]',
                '',
                '[var.top_level.artifact_classes]',
                'summary = "Artifacts first."',
                'admission = "Prefer report-style outputs here."',
                'entries = ["reports"]',
                '',
                '[var.top_level.runtime_subject_projections]',
                'summary = "Subject runtime roots."',
                'admission = "Keep only live subject state here."',
                'entries = ["system"]',
                '',
                '[var.reports]',
                'root_files = ["summary.json"]',
                'subdirs = ["quality"]',
                'singleton_files = ["quality/summary.md"]',
                '',
                '[var.evidence]',
                'root_files = ["latest.json"]',
                '',
                '[var.tools]',
                'subdirs = ["mcp"]',
                '',
                '[repo]',
                'cache_patterns = ["packages/**/__pycache__"]',
                '',
                '[tools]',
                'state_patterns = ["tools/x/state"]',
                'cache_patterns = ["tools/x/cache"]',
            ]
        )
        + '\n',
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
    finally:
        monkeypatch.delenv('DI_EFFECT_ARTIFACT_POLICY_PATH', raising=False)
        importlib.reload(module)
