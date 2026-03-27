"""Tests for semantic naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.semantic_naming_policy as semantic_naming_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'docs' in semantic_naming_policy.SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS
    assert 'scripts' in semantic_naming_policy.SEMANTIC_NAMING_SCAN_CODE_ROOTS
    assert 'openspec/changes' in semantic_naming_policy.SEMANTIC_NAMING_SCAN_CHANGE_ROOTS
    assert 'current' in semantic_naming_policy.SEMANTIC_NAMING_FORBIDDEN_TOKENS
    assert semantic_naming_policy.SEMANTIC_NAMING_SERIES_PREFIX_PATTERN.startswith('^(')
    assert any(
        entry.prefix == 'bp'
        for entry in semantic_naming_policy.SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES
    )
    assert semantic_naming_policy.SEMANTIC_NAMING_EXCEPTIONS == ()


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'semantic_naming.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[scan]',
                'markdown_roots = ["docs-custom"]',
                'code_roots = ["scripts-custom"]',
                'change_roots = ["openspec/changes"]',
                'skip_prefixes = ["docs/_generated"]',
                'skip_segments = ["__pycache__"]',
                '',
                '[forbidden]',
                'tokens = ["current"]',
                'series_prefix = "^([a-z]{2,5})-(\\\\d{2,3})-[a-z0-9-]+$"',
                '',
                '[[forbidden_patterns]]',
                'name = "full-picture"',
                'regex = "\\\\bfull-picture\\\\b"',
                'reason = "editorial posture"',
                '',
                '[[series_prefixes]]',
                'prefix = "bp"',
                'roots = ["docs/operations/blueprint"]',
                'meaning = "Blueprint sequence"',
                'status = "frozen"',
                '',
                '[[exceptions]]',
                'path = "docs/operations/blueprint/bp-001-current-state-full-picture.md"',
                'reason = "historical debt"',
                'tokens = ["current"]',
                'patterns = ["full-picture"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(semantic_naming_policy)
    try:
        assert module.SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS == ('docs-custom',)
        assert module.SEMANTIC_NAMING_FORBIDDEN_TOKENS == ('current',)
        assert module.SEMANTIC_NAMING_FORBIDDEN_PATTERNS[0].name == 'full-picture'
        assert module.SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES[0].prefix == 'bp'
        assert module.SEMANTIC_NAMING_EXCEPTIONS[0].patterns == ('full-picture',)
    finally:
        monkeypatch.delenv('DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)
