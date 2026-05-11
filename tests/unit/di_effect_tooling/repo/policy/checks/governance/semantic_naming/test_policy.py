"""Tests for semantic naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading as semantic_naming_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(payload: dict) -> None:
    semantic_naming_policy._apply_payload({}, payload)  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'docs' in semantic_naming_policy.SCAN_MARKDOWN_ROOTS
    assert 'packages' in semantic_naming_policy.SCAN_CODE_ROOTS
    assert 'openspec/changes' in semantic_naming_policy.SCAN_CHANGE_ROOTS
    assert semantic_naming_policy.EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert 'current' in semantic_naming_policy.FORBIDDEN_TOKENS
    assert semantic_naming_policy.SERIES_PREFIX_PATTERN.startswith('^(')
    assert any(entry.prefix == 'bp' for entry in semantic_naming_policy.REGISTERED_SERIES_PREFIXES)
    assert any(
        entry.prefix == 'adr' and 'docs/adr/accepted' in entry.roots
        for entry in semantic_naming_policy.REGISTERED_SERIES_PREFIXES
    )
    assert any(
        entry.prefix == 'dec' and 'docs/dec/accepted' in entry.roots
        for entry in semantic_naming_policy.REGISTERED_SERIES_PREFIXES
    )
    assert any(
        entry.name == 'generic-code-helper-module'
        for entry in semantic_naming_policy.FORBIDDEN_PATTERNS
    )
    assert semantic_naming_policy.EXCEPTIONS == ()


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'semantic_naming.toml'
    write_toml_mapping_text_file(
        policy_path,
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
    )
    monkeypatch.setenv('DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(semantic_naming_policy)
    try:
        assert module.SCAN_MARKDOWN_ROOTS == ('docs-custom',)
        assert module.EXCEPTION_REVIEW_WINDOW_DAYS == 30
        assert module.FORBIDDEN_TOKENS == ('current',)
        assert module.FORBIDDEN_PATTERNS[0].name == 'full-picture'
        assert module.REGISTERED_SERIES_PREFIXES[0].prefix == 'bp'
        assert module.EXCEPTIONS[0].owner == 'architecture-committee'
        assert module.EXCEPTIONS[0].expires_on == date(2099, 12, 31)
        assert module.EXCEPTIONS[0].change_slug == 'doc-naming-governance'
        assert module.EXCEPTIONS[0].patterns == ('full-picture',)
    finally:
        monkeypatch.delenv('DI_EFFECT_SEMANTIC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_apply_payload_requires_exception_owner() -> None:
    with pytest.raises(ValueError, match='owner'):
        _apply_payload(
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['packages'],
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


def test_apply_payload_rejects_exception_inside_review_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(semantic_naming_policy, 'utc_today', lambda: date(2026, 3, 28))

    with pytest.raises(ValueError, match='review window'):
        _apply_payload(
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['packages'],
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


def test_apply_payload_requires_exception_change_slug() -> None:
    with pytest.raises(ValueError, match='change_slug'):
        _apply_payload(
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['packages'],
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


def test_apply_payload_rejects_non_table_series_prefix_entry() -> None:
    with pytest.raises(TypeError, match='Expected series_prefixes list\\[table\\]'):
        _apply_payload(
            {
                'scan': {
                    'markdown_roots': ['docs'],
                    'code_roots': ['packages'],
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
                'series_prefixes': ['bp'],
                'exceptions': [],
            }
        )
