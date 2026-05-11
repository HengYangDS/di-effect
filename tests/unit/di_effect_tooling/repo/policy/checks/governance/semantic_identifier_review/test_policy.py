"""Tests for semantic identifier review policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.loading as module
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.structured_key import (
    SemanticIdentifierStructuredKeyReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.symbol import (
    SemanticIdentifierSymbolReview,
)
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    policy = module.load_semantic_identifier_review_policy()
    assert 'packages' in policy.scan_python_roots
    assert 'tests' in policy.module_scan_python_roots
    assert 'examples' in policy.module_scan_python_roots
    assert policy.structured_key_scan_python_roots == ('packages',)
    assert (
        'packages/di-effect-cli/src/di_effect_cli/control_plane'
        in policy.structured_key_exact_scan_python_roots
    )
    assert 'tests' not in policy.symbol_scan_python_roots
    assert 'helper' in policy.module_tokens
    assert policy.module_max_name_length == 30
    assert policy.module_max_name_length_python_roots == ('packages', 'examples', 'tools')
    assert 'owner' in policy.structured_key_exact_keys
    assert '_owner' in policy.structured_key_suffixes
    assert policy.symbol_max_name_length == 60
    assert any(
        entry.path == 'packages/di-effect-core/src/di_effect_core/scope/manager.py'
        and entry.decision == 'retain'
        for entry in policy.module_entries
    )
    assert any(entry.key == 'catalog_owner' for entry in policy.structured_key_entries)
    assert any(entry.symbol == 'merge_latest_rows' for entry in policy.symbol_entries)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'semantic_identifier_review.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                'module_entries = []',
                '',
                '[scan]',
                'python_roots = ["pkg"]',
                'module_python_roots = ["pkg"]',
                'structured_key_exact_python_roots = ["pkg/contracts.py"]',
                'structured_key_python_roots = ["pkg"]',
                'symbol_python_roots = ["pkg"]',
                'skip_prefixes = ["var"]',
                'skip_segments = ["__pycache__"]',
                '',
                '[module_review]',
                'tokens = ["helpers"]',
                'max_name_length_python_roots = ["pkg/modules"]',
                'max_name_length = 31',
                '',
                '[structured_key_review]',
                'exact_keys = ["owner"]',
                'suffixes = ["_owner"]',
                '',
                '[symbol_review]',
                'tokens = ["current"]',
                'max_name_length = 61',
                '',
                '[[structured_key_entries]]',
                'path = "pkg/runtime.py"',
                'key = "catalog_owner"',
                'decision = "retain"',
                'reason = "external metadata contract"',
                '',
                '[[symbol_entries]]',
                'path = "pkg/runtime.py"',
                'symbol = "current_subject"',
                'decision = "retain"',
                'reason = "runtime selector"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH', str(policy_path))
    module.load_semantic_identifier_review_policy.cache_clear()
    reloaded = importlib.reload(module)
    try:
        policy = reloaded.load_semantic_identifier_review_policy()
        assert policy.scan_python_roots == ('pkg',)
        assert policy.module_scan_python_roots == ('pkg',)
        assert policy.structured_key_exact_scan_python_roots == ('pkg/contracts.py',)
        assert policy.structured_key_scan_python_roots == ('pkg',)
        assert policy.symbol_scan_python_roots == ('pkg',)
        assert policy.module_tokens == ('helpers',)
        assert policy.module_max_name_length_python_roots == ('pkg/modules',)
        assert policy.module_max_name_length == 31
        assert policy.structured_key_exact_keys == ('owner',)
        assert policy.structured_key_suffixes == ('_owner',)
        assert policy.symbol_max_name_length == 61
        assert policy.module_entries == ()
        assert (
            SemanticIdentifierStructuredKeyReview(
                path='pkg/runtime.py',
                key='catalog_owner',
                decision='retain',
                reason='external metadata contract',
            ),
        ) == policy.structured_key_entries
        assert (
            SemanticIdentifierSymbolReview(
                path='pkg/runtime.py',
                symbol='current_subject',
                decision='retain',
                reason='runtime selector',
            ),
        ) == policy.symbol_entries
    finally:
        monkeypatch.delenv('DI_EFFECT_SEMANTIC_IDENTIFIER_REVIEW_POLICY_PATH', raising=False)
        reloaded.load_semantic_identifier_review_policy.cache_clear()
        importlib.reload(reloaded)


def test_apply_payload_rejects_retired_compatibility_surface_section() -> None:
    with pytest.raises(ValueError, match='compatibility_surface section is retired'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {'python_roots': ['pkg']},
                'module_review': {'tokens': ['utils']},
                'symbol_review': {'tokens': ['current']},
                'compatibility_surface': {'max_sunset_days': 30},
                'module_entries': [],
                'symbol_entries': [],
            }
        )


def test_apply_payload_rejects_retired_compatibility_metadata_fields() -> None:
    with pytest.raises(ValueError, match='retired compatibility metadata is not allowed'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {'python_roots': ['pkg']},
                'module_review': {'tokens': ['utils']},
                'symbol_review': {'tokens': ['current']},
                'module_entries': [
                    {
                        'path': 'pkg/compat_utils.py',
                        'decision': 'rename_planned',
                        'reason': 'rename pending',
                        'candidate': 'subject.py',
                        'canonical_import': 'pkg.subject',
                    }
                ],
                'symbol_entries': [],
            }
        )


def test_apply_payload_rejects_unsupported_compatibility_surface_decision() -> None:
    with pytest.raises(ValueError, match='Unsupported pkg/compat_utils.py.decision'):
        module._apply_payload(  # noqa: SLF001
            {
                'scan': {'python_roots': ['pkg']},
                'module_review': {'tokens': ['utils']},
                'symbol_review': {'tokens': ['current']},
                'module_entries': [
                    {
                        'path': 'pkg/compat_utils.py',
                        'decision': 'compatibility_surface',
                        'reason': 'compatibility bridge',
                        'candidate': 'subject.py',
                    }
                ],
                'symbol_entries': [],
            }
        )


def test_apply_payload_uses_scan_root_fallbacks() -> None:
    policy = module._apply_payload(  # noqa: SLF001
        {
            'scan': {
                'python_roots': ['pkg'],
            },
            'module_review': {'tokens': ['helpers']},
            'symbol_review': {'tokens': ['current']},
        }
    )

    assert policy.scan_python_roots == ('pkg',)
    assert policy.module_scan_python_roots == ('pkg',)
    assert policy.structured_key_scan_python_roots == ('pkg',)
    assert policy.structured_key_exact_scan_python_roots == ()
    assert policy.symbol_scan_python_roots == ('pkg',)
    assert policy.module_max_name_length == 0
    assert policy.module_max_name_length_python_roots == ('pkg',)
    assert policy.symbol_max_name_length == 0
