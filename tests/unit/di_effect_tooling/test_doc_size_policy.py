"""Tests for doc size policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.quality.size as doc_size_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_size_policy.DOC_SIZE_SOFT_THRESHOLD == 800
    assert doc_size_policy.DOC_SIZE_HARD_THRESHOLD == 1200


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_size.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[thresholds]',
                'soft = 200',
                'hard = 300',
                'default_max_jobs = 4',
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
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_SIZE_POLICY_PATH', raising=False)
        importlib.reload(module)
