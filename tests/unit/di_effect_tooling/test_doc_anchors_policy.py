"""Tests for doc anchors policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.content.anchors as doc_anchors_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_anchors_policy.DOC_ANCHORS_DEFAULT_ROOT == 'docs'
    assert not doc_anchors_policy.DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE
    assert not doc_anchors_policy.DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP
    assert not doc_anchors_policy.DOC_ANCHORS_DEFAULT_ONLY_READMES
    assert '.git' in doc_anchors_policy.DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS
    assert doc_anchors_policy.DOC_ANCHORS_HEADING_RE.pattern == r'^(#{1,6})\s+(.*)$'


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_anchors.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'root = "docs/custom"',
                'include_archive = true',
                'include_translation_backup = true',
                'only_readmes = true',
                'exclude_dirs = [".git", "tmp"]',
                '',
                '[patterns]',
                'heading = "^(##)\\\\s+(.*)$"',
                'link = "\\\\[[^\\\\]]+\\\\]\\\\(([^)]+)\\\\)"',
                'code_fence = "~~~.*?~~~"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_ANCHORS_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_anchors_policy)
    try:
        assert module.DOC_ANCHORS_DEFAULT_ROOT == 'docs/custom'
        assert module.DOC_ANCHORS_DEFAULT_INCLUDE_ARCHIVE
        assert module.DOC_ANCHORS_DEFAULT_INCLUDE_TRANSLATION_BACKUP
        assert module.DOC_ANCHORS_DEFAULT_ONLY_READMES
        assert module.DOC_ANCHORS_DEFAULT_EXCLUDE_DIRS == ('.git', 'tmp')
        assert module.DOC_ANCHORS_HEADING_RE.pattern == r'^(##)\s+(.*)$'
        assert module.DOC_ANCHORS_CODE_FENCE_RE.pattern == r'~~~.*?~~~'
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_ANCHORS_POLICY_PATH', raising=False)
        importlib.reload(module)
