"""Tests for doc naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.doc_naming_policy as doc_naming_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_naming_policy.DOC_NAMING_GENERAL_PATTERN.startswith('^[a-z]')
    assert doc_naming_policy.DOC_NAMING_GOVERNED_ROOT == 'docs'
    assert doc_naming_policy.DOC_NAMING_DOCS_CONVENTION_FILES == (
        'README.md',
        'CHANGELOG.md',
    )
    assert 'README.md' in doc_naming_policy.DOC_NAMING_REPO_CONVENTION_FILES
    assert 'SKILL.md' in doc_naming_policy.DOC_NAMING_REPO_CONVENTION_FILES
    assert doc_naming_policy.DOC_NAMING_ROOT_ALLOW_FILES == ('AGENTS.md',)
    assert isinstance(doc_naming_policy.DOC_NAMING_ORDERED_DIRS, tuple)
    assert len(doc_naming_policy.DOC_NAMING_ORDERED_DIRS) > 0
    # Legacy aliases still work
    assert doc_naming_policy.DOC_NAMING_NAME_PATTERN == doc_naming_policy.DOC_NAMING_GENERAL_PATTERN
    assert (
        doc_naming_policy.DOC_NAMING_EXEMPT_FILES
        == doc_naming_policy.DOC_NAMING_DOCS_CONVENTION_FILES
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_naming.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[patterns]',
                'general = "^[a-z][a-z0-9-]*\\\\.md$"',
                'ordered = "^\\\\d{2}-[a-z][a-z0-9-]*\\\\.md$"',
                'adr = "^ADR-\\\\d{3}-[A-Z0-9_-]+\\\\.md$"',
                'forbidden = "^\\\\d{2}_[A-Z]"',
                '',
                '[scope]',
                'governed_root = "docs-custom"',
                '',
                '[allow]',
                'exempt = ["README.md", "CHANGELOG.md"]',
                'repo_convention_files = ["README.md", "SKILL.md"]',
                'root_allow_files = ["AGENTS.md"]',
                'ordered_dirs = ["dec", "blueprint"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_naming_policy)
    try:
        assert module.DOC_NAMING_GOVERNED_ROOT == 'docs-custom'
        assert module.DOC_NAMING_GENERAL_PATTERN == '^[a-z][a-z0-9-]*\\.md$'
        assert module.DOC_NAMING_EXEMPT_FILES == ('README.md', 'CHANGELOG.md')
        assert module.DOC_NAMING_REPO_CONVENTION_FILES == ('README.md', 'SKILL.md')
        assert module.DOC_NAMING_ROOT_ALLOW_FILES == ('AGENTS.md',)
        assert module.DOC_NAMING_ORDERED_DIRS == ('dec', 'blueprint')
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)
