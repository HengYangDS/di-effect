"""Tests for format check scope helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.format import checks as format_checks

# ============================================================================
# Tests
# ============================================================================


def test_collect_extension_violations_scoped_uses_scope_paths(tmp_path):
    docs_yaml = tmp_path / 'docs' / 'tool.yaml'
    docs_yaml.parent.mkdir(parents=True, exist_ok=True)
    docs_yaml.write_text('a: 1\n', encoding='utf-8')

    violations = format_checks.collect_extension_violations_scoped(
        tmp_path,
        scope_paths=['docs/tool.yaml'],
    )

    assert violations == [('docs/tool.yaml', '.yaml')]


def test_collect_json_allowlist_violations_scoped_uses_scope_paths(tmp_path):
    config_json = tmp_path / '.config' / 'tooling' / 'automation' / 'learning_sources.json'
    config_json.parent.mkdir(parents=True, exist_ok=True)
    config_json.write_text('{"ok": true}\n', encoding='utf-8')

    violations = format_checks.collect_json_allowlist_violations_scoped(
        tmp_path,
        scope_paths=['.config/tooling/automation/learning_sources.json'],
    )

    assert violations == ['.config/tooling/automation/learning_sources.json']
