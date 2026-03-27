"""Tests for doc uniqueness policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.doc_uniqueness_policy as doc_uniqueness_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_uniqueness_policy.DOC_UNIQUENESS_DEFAULT_ROOT == 'docs'
    assert doc_uniqueness_policy.DOC_UNIQUENESS_DEFAULT_THRESHOLD == 0.95
    assert doc_uniqueness_policy.DOC_UNIQUENESS_CODE_FENCE_RE


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_uniqueness.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[defaults]',
                'root = "docs/custom"',
                'threshold = 0.9',
                'max_pairs = 10',
                'min_length_ratio = 0.7',
                '',
                '[filters]',
                'skip_filenames = ["A.md"]',
                'skip_path_substrings = ["legacy"]',
                '',
                '[patterns]',
                'code_fence = "```x```"',
                'link = "\\\\[(.*)\\\\]\\\\((.*)\\\\)"',
                'space = "\\\\s+"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_uniqueness_policy)
    try:
        assert module.DOC_UNIQUENESS_DEFAULT_ROOT == 'docs/custom'
        assert module.DOC_UNIQUENESS_DEFAULT_THRESHOLD == 0.9
        assert module.DOC_UNIQUENESS_DEFAULT_MAX_PAIRS == 10
        assert module.DOC_UNIQUENESS_MIN_LENGTH_RATIO == 0.7
        assert module.DOC_UNIQUENESS_SKIP_FILENAMES == ('A.md',)
        assert module.DOC_UNIQUENESS_SKIP_PATH_SUBSTRINGS == ('legacy',)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH', raising=False)
        importlib.reload(module)
