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
    assert 'README.md' in doc_naming_policy.DOC_NAMING_EXEMPT_FILES
    assert isinstance(doc_naming_policy.DOC_NAMING_ORDERED_DIRS, tuple)
    assert len(doc_naming_policy.DOC_NAMING_ORDERED_DIRS) > 0
    # Legacy aliases still work
    assert doc_naming_policy.DOC_NAMING_NAME_PATTERN == doc_naming_policy.DOC_NAMING_GENERAL_PATTERN
    assert (
        doc_naming_policy.DOC_NAMING_ROOT_ALLOW_FILES == doc_naming_policy.DOC_NAMING_EXEMPT_FILES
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
                '[allow]',
                'exempt = ["README.md"]',
                'ordered_dirs = ["dec", "blueprint"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_naming_policy)
    try:
        assert module.DOC_NAMING_GENERAL_PATTERN == '^[a-z][a-z0-9-]*\\.md$'
        assert module.DOC_NAMING_EXEMPT_FILES == ('README.md',)
        assert module.DOC_NAMING_ORDERED_DIRS == ('dec', 'blueprint')
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)
