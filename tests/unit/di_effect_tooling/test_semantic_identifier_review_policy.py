"""Tests for semantic identifier review policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import pytest

import di_effect_tooling.repo.semantic_identifier_review_policy as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert module.SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS == 180
    assert 'packages' in module.SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS
    assert 'tests' in module.SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS
    assert 'examples' in module.SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS
    assert 'tests' not in module.SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS
    assert 'helper' in module.SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS
    assert any(
        entry.path == 'packages/di-effect-core/src/di_effect_core/scope/manager.py'
        and entry.decision == 'retain'
        for entry in module.SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES
    )
    assert any(
        entry.symbol == 'merge_latest_rows'
        for entry in module.SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'semantic_identifier_review.toml'
    policy_path.write_text(
        '\n'.join(
            [
                'module_entries = []',
                '',
                '[scan]',
                'python_roots = ["pkg"]',
                'module_python_roots = ["pkg"]',
                'symbol_python_roots = ["pkg"]',
                'skip_prefixes = ["var"]',
                'skip_segments = ["__pycache__"]',
                '',
                '[module_review]',
                'tokens = ["helpers"]',
                '',
                '[symbol_review]',
                'tokens = ["current"]',
                '',
                '[compatibility_surface]',
                'max_sunset_days = 30',
                '',
                '[[symbol_entries]]',
                'path = "pkg/runtime.py"',
                'symbol = "current_subject"',
                'decision = "retain"',
                'reason = "runtime selector"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH', str(policy_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded.SEMANTIC_IDENTIFIER_REVIEW_COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS == 30
        assert reloaded.SEMANTIC_IDENTIFIER_REVIEW_SCAN_PYTHON_ROOTS == ('pkg',)
        assert reloaded.SEMANTIC_IDENTIFIER_REVIEW_MODULE_SCAN_PYTHON_ROOTS == ('pkg',)
        assert reloaded.SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_SCAN_PYTHON_ROOTS == ('pkg',)
        assert reloaded.SEMANTIC_IDENTIFIER_REVIEW_MODULE_TOKENS == ('helpers',)
        assert reloaded.SEMANTIC_IDENTIFIER_REVIEW_MODULE_ENTRIES == ()
        assert (
            reloaded.SemanticIdentifierSymbolReview(
                path='pkg/runtime.py',
                symbol='current_subject',
                decision='retain',
                reason='runtime selector',
            ),
        ) == reloaded.SEMANTIC_IDENTIFIER_REVIEW_SYMBOL_ENTRIES
    finally:
        monkeypatch.delenv('DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH', raising=False)
        importlib.reload(reloaded)


def test_apply_payload_requires_compatibility_surface_metadata():
    with pytest.raises(ValueError, match='change_slug'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {'python_roots': ['pkg']},
                'module_review': {'tokens': ['utils']},
                'symbol_review': {'tokens': ['current']},
                'compatibility_surface': {'max_sunset_days': 30},
                'module_entries': [
                    {
                        'path': 'pkg/legacy_utils.py',
                        'decision': 'compatibility_surface',
                        'reason': 'temporary shim',
                        'candidate': 'subject.py',
                        'canonical_import': 'pkg.subject',
                        'owner': 'package:pkg',
                        'sunset': '2026-06-30',
                        'notice_path': 'docs/migration.md',
                        'change_slug': '',
                        'allowed_legacy_import_paths': [],
                    }
                ],
                'symbol_entries': [],
            }
        )
