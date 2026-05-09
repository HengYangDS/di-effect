"""Tests for doc uniqueness policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.quality.uniqueness as doc_uniqueness_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_uniqueness_policy.DOC_UNIQUENESS_DEFAULT_ROOT == 'docs'
    assert doc_uniqueness_policy.DOC_UNIQUENESS_DEFAULT_THRESHOLD == 0.95
    assert doc_uniqueness_policy.DOC_UNIQUENESS_CODE_FENCE_RE


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_uniqueness.toml'
    write_toml_mapping(
        policy_path,
        {
            'defaults': {
                'root': 'docs/custom',
                'threshold': 0.9,
                'max_pairs': 10,
                'min_length_ratio': 0.7,
            },
            'filters': {
                'skip_filenames': ['A.md'],
                'skip_path_substrings': ['retired'],
            },
            'patterns': {
                'code_fence': '```x```',
                'link': r'\[(.*)\]\((.*)\)',
                'space': r'\s+',
            },
        },
    )
    monkeypatch.setenv('DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_uniqueness_policy)
    try:
        assert module.DOC_UNIQUENESS_DEFAULT_ROOT == 'docs/custom'
        assert module.DOC_UNIQUENESS_DEFAULT_THRESHOLD == 0.9
        assert module.DOC_UNIQUENESS_DEFAULT_MAX_PAIRS == 10
        assert module.DOC_UNIQUENESS_MIN_LENGTH_RATIO == 0.7
        assert module.DOC_UNIQUENESS_SKIP_FILENAMES == ('A.md',)
        assert module.DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS == ('retired',)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH', raising=False)
        importlib.reload(module)
