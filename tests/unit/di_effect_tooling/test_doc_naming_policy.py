"""Tests for doc naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import doc_naming_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_naming_policy.DOC_NAMING_NAME_PATTERN.startswith('^\\d{2}_')
    assert 'README.md' in doc_naming_policy.DOC_NAMING_ROOT_ALLOW_FILES
    assert 'ADR_TEMPLATE.md' in doc_naming_policy.DOC_NAMING_ADR_ALLOW_FILES


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_naming.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[patterns]',
                'name = "^DOC_[A-Z]+\\\\.md$"',
                'adr = "^ADR-[0-9]+-[A-Z]+\\\\.md$"',
                'double_prefix = "^DOC_DOC_"',
                '',
                '[allow]',
                'root = ["README.md", "INDEX.md"]',
                'adr = ["README.md", "ADR_INDEX.md"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_naming_policy)
    try:
        assert module.DOC_NAMING_NAME_PATTERN == '^DOC_[A-Z]+\\.md$'
        assert module.DOC_NAMING_ADR_PATTERN == '^ADR-[0-9]+-[A-Z]+\\.md$'
        assert module.DOC_NAMING_DOUBLE_PREFIX_PATTERN == '^DOC_DOC_'
        assert module.DOC_NAMING_ROOT_ALLOW_FILES == ('README.md', 'INDEX.md')
        assert module.DOC_NAMING_ADR_ALLOW_FILES == ('README.md', 'ADR_INDEX.md')
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)
