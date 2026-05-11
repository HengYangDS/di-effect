"""Tests for commit message policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.governance.commit_messages as commit_message_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'feat' in commit_message_policy.COMMIT_TYPES
    assert commit_message_policy.COMMIT_SUBJECT_MAX == 72
    assert 'draft:' in commit_message_policy.MR_TITLE_DRAFT_PREFIXES


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'commit_message.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[conventional_commits]',
                'types = ["feat", "fix", "sec"]',
                'subject_max = 88',
                'mr_title_draft_prefixes = ["draft:", "wip:", "temp:"]',
                'project_override_file = "./cfg/git.toml"',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_COMMIT_MESSAGE_POLICY_PATH', str(policy_path))
    module = importlib.reload(commit_message_policy)
    try:
        assert module.COMMIT_TYPES == ('feat', 'fix', 'sec')
        assert module.COMMIT_SUBJECT_MAX == 88
        assert module.MR_TITLE_DRAFT_PREFIXES == ('draft:', 'wip:', 'temp:')
        assert module.PROJECT_OVERRIDE_FILE == 'cfg/git.toml'
    finally:
        monkeypatch.delenv('DI_EFFECT_COMMIT_MESSAGE_POLICY_PATH', raising=False)
        importlib.reload(module)
