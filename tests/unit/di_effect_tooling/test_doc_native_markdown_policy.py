"""Tests for doc native markdown policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.doc_native_markdown_policy as doc_native_markdown_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_FENCE_RE.pattern == r'^\s*([`~]{3,})(.*)$'
    assert (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE.pattern
        == r'^\s*\.\.\s+[A-Za-z0-9_-]+::'
    )
    assert (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_MYST_ROLE_RE.pattern
        == r'\{(ref|doc|download|numref|cite)\}'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_native_markdown.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[patterns]',
                'fence = "^~~~(.*)$"',
                'myst_fence = "^~~~\\\\{"',
                'rst_directive = "^\\\\.\\\\.\\\\s+note::"',
                'myst_directive = "^:::\\\\{note\\\\}"',
                'role = ":(ref|doc):`"',
                'myst_role = "\\\\{(ref|doc)\\\\}"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_native_markdown_policy)
    try:
        assert module.DOC_NATIVE_MARKDOWN_FENCE_RE.pattern == r'^~~~(.*)$'
        assert module.DOC_NATIVE_MARKDOWN_MYST_FENCE_RE.pattern == r'^~~~\{'
        assert module.DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE.pattern == r'^\.\.\s+note::'
        assert module.DOC_NATIVE_MARKDOWN_MYST_DIRECTIVE_RE.pattern == r'^:::\{note\}'
        assert module.DOC_NATIVE_MARKDOWN_ROLE_RE.pattern == r':(ref|doc):`'
        assert module.DOC_NATIVE_MARKDOWN_MYST_ROLE_RE.pattern == r'\{(ref|doc)\}'
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH', raising=False)
        importlib.reload(module)
