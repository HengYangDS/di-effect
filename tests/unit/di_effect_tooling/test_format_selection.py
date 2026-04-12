"""Tests for format selection helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.format.policy as format_selection
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_allowed_prefixes_for_extension_returns_copy() -> None:
    allowed = format_selection.allowed_prefixes_for_extension('.yaml')
    assert '.config/' in allowed
    allowed.remove('.config/')
    assert '.config/' in format_selection.allowed_prefixes_for_extension('.yaml')


def test_is_extension_allowed_respects_root_allowed_files() -> None:
    assert format_selection.is_extension_allowed('.readthedocs.yml', '.yml') is True
    assert format_selection.is_extension_allowed('.pre-commit-fast.yaml', '.yaml') is True


def test_is_extension_allowed_prefixes() -> None:
    assert format_selection.is_extension_allowed('.config/tools/tool.yaml', '.yaml') is True
    assert (
        format_selection.is_extension_allowed('openspec/changes/demo/.openspec.yaml', '.yaml')
        is True
    )
    assert (
        format_selection.is_extension_allowed(
            'skills/di-effect-feature-delivery/agents/interface.yaml', '.yaml'
        )
        is True
    )
    assert format_selection.is_extension_allowed('docs/tool.yaml', '.yaml') is False


def test_is_json_allowed_file_and_prefix() -> None:
    assert format_selection.is_json_allowed('resources/locks/release.lock.json') is True
    assert format_selection.is_json_allowed('system/kernel.schema.json') is True
    assert format_selection.is_json_allowed('system/pivot.schema.json') is True
    assert (
        format_selection.is_json_allowed('resources/locks/section-governance.baseline.json')
        is False
    )
    assert format_selection.is_json_allowed('resources/schema/example.json') is True
    assert (
        format_selection.is_json_allowed('.config/tooling/automation/learning_sources.json')
        is False
    )
    assert format_selection.is_json_allowed('configs/example.json') is False


def test_is_tool_bound_prefix() -> None:
    assert format_selection.is_tool_bound_prefix('.config/ci/tool.yaml') is True
    assert format_selection.is_tool_bound_prefix('openspec/config.yaml') is True
    assert format_selection.is_tool_bound_prefix('docs/ci/tool.yaml') is False


def test_is_extension_allowed_txt_contracts() -> None:
    assert (
        format_selection.is_extension_allowed('packages/di-effect-core/requirements.txt', '.txt')
        is True
    )
    assert (
        format_selection.is_extension_allowed(
            'tests/snapshots/unit/di_effect_cli/test_doctor/doctor_graph_summary.txt',
            '.txt',
        )
        is True
    )
    assert format_selection.is_extension_allowed('notes/todo.txt', '.txt') is False


def test_is_extension_allowed_runtime_artifacts() -> None:
    assert format_selection.is_extension_allowed('var/evidence/run.log', '.log') is True
    assert format_selection.is_extension_allowed('var/evidence/events.jsonl', '.jsonl') is True
    assert format_selection.is_extension_allowed('tools/run.log', '.log') is False
    assert format_selection.is_extension_allowed('logs/events.jsonl', '.jsonl') is False


def test_is_extension_allowed_rejects_disallowed_extensions() -> None:
    assert format_selection.is_extension_allowed('tools/example.ndjson', '.ndjson') is False
    assert (
        format_selection.is_extension_allowed('.config/tooling/spec/example.json5', '.json5')
        is False
    )


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'format_selection.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[root]',
                'allowed_files = [".example.yml"]',
                '',
                '[txt]',
                'prefixes = ["docs/"]',
                'allowed_files = ["docs/special.txt"]',
                '',
                '[extensions]',
                'disallowed = [".ndjson"]',
                '',
                '[json]',
                'allowed_files = ["resources/custom.json"]',
                'allowed_prefixes = ["schemas/"]',
                '',
                '[json.disallowed]',
                '"old.json" = "use toml"',
                '',
                '[extension_allowlist]',
                '".yaml" = ["docs/"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_FORMAT_SELECTION_POLICY_PATH', str(policy_path))
    module = importlib.reload(format_selection)
    try:
        assert {'.example.yml'} == module.ROOT_ALLOWED_FILES
        assert {'docs/'} == module.TXT_PREFIXES
        assert {'docs/special.txt'} == module.TXT_ALLOWED_FILES
        assert {'.ndjson'} == module.DISALLOWED_EXTENSIONS
        assert {'resources/custom.json'} == module.JSON_ALLOWED_FILES
        assert {'schemas/'} == module.JSON_ALLOWED_PREFIXES
        assert module.DISALLOWED_JSON == {'old.json': 'use toml'}
        assert module.EXT_ALLOWLIST['.yaml'] == {'docs/'}
    finally:
        monkeypatch.delenv('DI_EFFECT_FORMAT_SELECTION_POLICY_PATH', raising=False)
        importlib.reload(module)
