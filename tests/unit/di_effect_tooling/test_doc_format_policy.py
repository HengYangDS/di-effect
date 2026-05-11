"""Tests for doc format policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.content.format as doc_format_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert doc_format_policy.DOC_FORMAT_MAX_ISSUES_PER_FILE == 10
    assert doc_format_policy.DOC_FORMAT_BASELINE_PATH is None
    assert doc_format_policy.DOC_FORMAT_MIN_TABLE_COLS == 2
    assert doc_format_policy.DOC_FORMAT_MAX_TABLE_COLS == 9
    assert 'bash' in doc_format_policy.DOC_FORMAT_ALLOWED_FENCE_LANGS


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_format.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[limits]',
                'max_issues_per_file = 2',
                'max_files = 5',
                'default_max_jobs = 3',
                'baseline_path = "./docs/base.txt"',
                '',
                '[tables]',
                'min_cols = 1',
                'max_cols = 9',
                'ordered_list_subitem_indent = 5',
                '',
                '[code_fences]',
                'allowed_languages = ["text", "python"]',
                'command_languages = ["python"]',
                'bash_prompt_prefixes = ["> "]',
                'powershell_prompt_prefixes = ["PS# "]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_FORMAT_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_format_policy)
    try:
        assert module.DOC_FORMAT_MAX_ISSUES_PER_FILE == 2
        assert module.DOC_FORMAT_MAX_FILES == 5
        assert module.DOC_FORMAT_DEFAULT_MAX_JOBS == 3
        assert Path('docs/base.txt') == module.DOC_FORMAT_BASELINE_PATH
        assert module.DOC_FORMAT_MIN_TABLE_COLS == 1
        assert module.DOC_FORMAT_MAX_TABLE_COLS == 9
        assert module.DOC_FORMAT_ORDERED_LIST_SUBITEM_INDENT == 5
        assert module.DOC_FORMAT_ALLOWED_FENCE_LANGS == ('text', 'python')
        assert module.DOC_FORMAT_COMMAND_FENCE_LANGS == ('python',)
        assert module.DOC_FORMAT_BASH_PROMPT_PREFIXES == ('> ',)
        assert module.DOC_FORMAT_POWERSHELL_PROMPT_PREFIXES == ('PS# ',)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_FORMAT_POLICY_PATH', raising=False)
        importlib.reload(module)
