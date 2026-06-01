"""Tests for doc native markdown policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.content.native_markdown as doc_native_markdown_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_FENCE_RE.pattern == r'^\s*([`~]{3,})(.*)$'
    assert (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_RST_DIRECTIVE_RE.pattern
        == r'^\s*\.\.\s+[A-Za-z0-9_-]+::'
    )
    assert (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_MYST_ROLE_RE.pattern
        == r'\{(ref|doc|download|numref|cite)\}'
    )
    assert doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS == (
        'reference',
        'source',
    )
    assert (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_DEFINITION_LABEL_PATTERNS
        == ('^ref-[0-9]+$',)
    )
    semantic_key_scopes = doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PATH_GLOBS
    assert 'rules/**/*.md' in semantic_key_scopes
    assert 'README.md' in semantic_key_scopes
    assert 'openspec/specs/**/*.md' in semantic_key_scopes
    assert 'openspec/changes/**/*.md' in semantic_key_scopes
    assert 'skills/**/*.md' in semantic_key_scopes
    assert 'policy' in (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_REFERENCE_SEMANTIC_DEFINITION_LABEL_PREFIXES
    )
    assert 'implementation' in (
        doc_native_markdown_policy.DOC_NATIVE_MARKDOWN_REFERENCE_SUGGESTED_ROLE_LABELS
    )
    assert (
        doc_native_markdown_policy.load_reference_label_policy().archive_path_segments
        == frozenset({'archive'})
    )
    canonical_targets = {
        row.target_path: row.labels
        for row in doc_native_markdown_policy.load_reference_label_policy().canonical_target_labels
    }
    assert canonical_targets['docs/_meta/agent_manifest.json'] == ('agent manifest',)
    assert canonical_targets['docs/_meta/agent_directives/command_plane_convergence.json'] == (
        'command-plane directive JSON',
    )
    assert canonical_targets['docs/_meta'] == ('Doc metadata',)
    assert canonical_targets['.config/tooling/repo'] == ('Repo policy',)
    assert canonical_targets['rules/guidelines'] == ('Guidelines Index',)
    assert canonical_targets['rules/guidelines/decision'] == ('decision pages',)
    assert canonical_targets['rules/guidelines/reference'] == ('reference pages',)
    assert canonical_targets['.aiassistant/rules'] == ('scoped AI Assistant rules',)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_native_markdown.toml'
    write_toml_mapping_text_file(
        policy_path,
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
        assert module.DOC_NATIVE_MARKDOWN_REFERENCE_GENERIC_LABELS == ('reference', 'source')
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH', raising=False)
        importlib.reload(module)
