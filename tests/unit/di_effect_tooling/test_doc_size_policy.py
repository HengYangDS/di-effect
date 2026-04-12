"""Tests for doc size policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.doc_size_policy as doc_size_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_size_policy.DOC_SIZE_SOFT_THRESHOLD == 800
    assert doc_size_policy.DOC_SIZE_HARD_THRESHOLD == 1200
    assert doc_size_policy.DOC_SIZE_EXEMPT_FILENAMES == ()


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_size.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[thresholds]',
                'soft = 200',
                'hard = 300',
                'default_max_jobs = 4',
                '',
                '[exemptions]',
                'path_exemptions_filename = "x.txt"',
                'file_names = ["A.md"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_SIZE_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_size_policy)
    try:
        assert module.DOC_SIZE_SOFT_THRESHOLD == 200
        assert module.DOC_SIZE_HARD_THRESHOLD == 300
        assert module.DOC_SIZE_DEFAULT_MAX_JOBS == 4
        assert module.DOC_SIZE_PATH_EXEMPTIONS_FILENAME == 'x.txt'
        assert module.DOC_SIZE_EXEMPT_FILENAMES == ('A.md',)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_SIZE_POLICY_PATH', raising=False)
        importlib.reload(module)
