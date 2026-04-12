"""Tests for doc redirect mapping policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.doc_redirect_mapping_policy as module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert module.DOC_REDIRECT_MAPPING_REDIRECTS_PATH == 'docs/_meta/redirects.toml'
    assert module.DOC_REDIRECT_MAPPING_SOURCES[0].label == (
        'normalize_research_legacy_links.EXPLICIT_REPO_MAPPINGS'
    )
    assert module.DOC_REDIRECT_MAPPING_SOURCES[0].file_path == (
        'scripts/maintenance/normalize_research_legacy_links.py'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_redirect_mapping.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[redirects]',
                'path = "docs/_meta/custom-redirects.toml"',
                '',
                '[[mapping_sources]]',
                'label = "custom.MAPPINGS"',
                'module = "scripts.custom.module"',
                'attribute = "MAPPINGS"',
                'file_path = "scripts/custom/module.py"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_REDIRECT_MAPPING_POLICY_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.DOC_REDIRECT_MAPPING_REDIRECTS_PATH == 'docs/_meta/custom-redirects.toml'
        assert (
            reloaded.DocRedirectMappingSource(
                label='custom.MAPPINGS',
                module='scripts.custom.module',
                attribute='MAPPINGS',
                file_path='scripts/custom/module.py',
            ),
        ) == reloaded.DOC_REDIRECT_MAPPING_SOURCES
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_REDIRECT_MAPPING_POLICY_PATH', raising=False)
        importlib.reload(reloaded)
