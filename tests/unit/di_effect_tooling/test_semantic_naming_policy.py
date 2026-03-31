"""Tests for semantic naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import date

import pytest

import di_effect_tooling.repo.semantic_naming_policy as semantic_naming_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'docs' in semantic_naming_policy.SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS
    assert 'scripts' in semantic_naming_policy.SEMANTIC_NAMING_SCAN_CODE_ROOTS
    assert 'openspec/changes' in semantic_naming_policy.SEMANTIC_NAMING_SCAN_CHANGE_ROOTS
    assert semantic_naming_policy.SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert 'current' in semantic_naming_policy.SEMANTIC_NAMING_FORBIDDEN_TOKENS
    assert semantic_naming_policy.SEMANTIC_NAMING_SERIES_PREFIX_PATTERN.startswith('^(')
    assert any(
        entry.prefix == 'bp'
        for entry in semantic_naming_policy.SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES
    )
    assert any(
        entry.prefix == 'adr' and 'docs/adr/accepted' in entry.roots
        for entry in semantic_naming_policy.SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES
    )
    assert any(
        entry.prefix == 'dec' and 'docs/dec/accepted' in entry.roots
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
                '[exception_review]',
                'window_days = 30',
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
                'owner = "architecture-committee"',
                'reason = "historical debt"',
                'expires_on = "2099-12-31"',
                'change_slug = "doc-naming-governance"',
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
        assert module.SEMANTIC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS == 30
        assert module.SEMANTIC_NAMING_FORBIDDEN_TOKENS == ('current',)
        assert module.SEMANTIC_NAMING_FORBIDDEN_PATTERNS[0].name == 'full-picture'
        assert module.SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES[0].prefix == 'bp'
        assert module.SEMANTIC_NAMING_EXCEPTIONS[0].owner == 'architecture-committee'
        assert module.SEMANTIC_NAMING_EXCEPTIONS[0].expires_on == date(2099, 12, 31)
        assert module.SEMANTIC_NAMING_EXCEPTIONS[0].change_slug == 'doc-naming-governance'
        assert module.SEMANTIC_NAMING_EXCEPTIONS[0].patterns == ('full-picture',)
    finally:
        monkeypatch.delenv('DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_apply_payload_requires_exception_owner():
    with pytest.raises(ValueError, match='owner'):
        semantic_naming_policy._apply_payload(  # noqa: SLF001
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['scripts'],
                    'change_roots': ['openspec/changes'],
                    'skip_prefixes': [],
                    'skip_segments': [],
                },
                'exception_review': {'window_days': 30},
                'forbidden': {
                    'tokens': ['current'],
                    'series_prefix': '^([a-z]{2,5})-(\\d{2,3})-[a-z0-9-]+$',
                },
                'forbidden_patterns': [],
                'series_prefixes': [],
                'exceptions': [
                    {
                        'path': 'docs/guides/current-guide.md',
                        'reason': 'historical debt',
                        'expires_on': '2099-12-31',
                        'change_slug': 'doc-naming-governance',
                        'tokens': ['current'],
                        'patterns': [],
                    }
                ],
            }
        )


def test_apply_payload_rejects_exception_inside_review_window(monkeypatch):
    monkeypatch.setattr(semantic_naming_policy, '_current_utc_date', lambda: date(2026, 3, 28))

    with pytest.raises(ValueError, match='review window'):
        semantic_naming_policy._apply_payload(  # noqa: SLF001
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['scripts'],
                    'change_roots': ['openspec/changes'],
                    'skip_prefixes': [],
                    'skip_segments': [],
                },
                'exception_review': {'window_days': 30},
                'forbidden': {
                    'tokens': ['current'],
                    'series_prefix': '^([a-z]{2,5})-(\\d{2,3})-[a-z0-9-]+$',
                },
                'forbidden_patterns': [],
                'series_prefixes': [],
                'exceptions': [
                    {
                        'path': 'docs/guides/current-guide.md',
                        'owner': 'architecture-committee',
                        'reason': 'historical debt',
                        'expires_on': '2026-04-20',
                        'change_slug': 'doc-naming-governance',
                        'tokens': ['current'],
                        'patterns': [],
                    }
                ],
            }
        )


def test_apply_payload_requires_exception_change_slug():
    with pytest.raises(ValueError, match='change_slug'):
        semantic_naming_policy._apply_payload(  # noqa: SLF001
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['scripts'],
                    'change_roots': ['openspec/changes'],
                    'skip_prefixes': [],
                    'skip_segments': [],
                },
                'exception_review': {'window_days': 30},
                'forbidden': {
                    'tokens': ['current'],
                    'series_prefix': '^([a-z]{2,5})-(\\d{2,3})-[a-z0-9-]+$',
                },
                'forbidden_patterns': [],
                'series_prefixes': [],
                'exceptions': [
                    {
                        'path': 'docs/guides/current-guide.md',
                        'owner': 'architecture-committee',
                        'reason': 'historical debt',
                        'expires_on': '2099-12-31',
                        'tokens': ['current'],
                        'patterns': [],
                    }
                ],
            }
        )


def test_as_iso_date_parses_valid_date() -> None:
    assert semantic_naming_policy._as_iso_date('2099-12-31', label='expires_on') == date(
        2099,
        12,
        31,
    )
