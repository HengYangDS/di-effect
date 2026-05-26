"""Tests for format-policy audit helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.format.policy.checks as format_checks

# ============================================================================
# Tests
# ============================================================================


def test_collect_extension_violations_uses_scope_paths(tmp_path: Path) -> None:
    docs_yaml = tmp_path / 'docs' / 'tool.yaml'
    docs_yaml.parent.mkdir(parents=True, exist_ok=True)
    docs_yaml.write_text('a: 1\n', encoding='utf-8')

    violations = format_checks.collect_extension_violations(
        tmp_path,
        scope_paths=['docs/tool.yaml'],
    )

    assert violations == [('docs/tool.yaml', '.yaml')]


def test_collect_disallowed_file_violations_uses_scope_paths(tmp_path: Path) -> None:
    retired_yaml = tmp_path / '.config' / 'tooling' / 'repo' / 'skill_proofs.yaml'
    retired_yaml.parent.mkdir(parents=True, exist_ok=True)
    retired_yaml.write_text('version: 1\n', encoding='utf-8')

    violations = format_checks.collect_disallowed_file_violations(
        tmp_path,
        scope_paths=['.config/tooling/repo/skill_proofs.yaml'],
    )

    assert violations == [
        (
            '.config/tooling/repo/skill_proofs.yaml',
            'Use .config/tooling/repo/skill_proofs.toml; the skill proof ledger is '
            'human-authored repo policy.',
        )
    ]


def test_collect_json_allowlist_violations_uses_scope_paths(tmp_path: Path) -> None:
    config_json = tmp_path / '.config' / 'tooling' / 'automation' / 'learning_sources.json'
    config_json.parent.mkdir(parents=True, exist_ok=True)
    config_json.write_text('{"ok": true}\n', encoding='utf-8')

    violations = format_checks.collect_json_allowlist_violations(
        tmp_path,
        scope_paths=['.config/tooling/automation/learning_sources.json'],
    )

    assert violations == ['.config/tooling/automation/learning_sources.json']
