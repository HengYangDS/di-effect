"""Tests for format-selection policy rules."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.format.policy.paths as format_paths
import di_effect_tooling.format.policy.selection as format_selection
import di_effect_tooling.format.policy.state as format_policy_state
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
            'skills/di-effect-code-change-implementation/agents/interface.yaml', '.yaml'
        )
        is True
    )
    assert format_selection.is_extension_allowed('docs/tool.yaml', '.yaml') is False


def test_is_json_allowed_file_and_prefix() -> None:
    assert format_selection.is_json_allowed('resources/locks/release.lock.json') is True
    assert (
        format_selection.is_json_allowed(
            'packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/resources.json'
        )
        is True
    )
    assert (
        format_selection.is_json_allowed(
            'examples/var/artifacts/e2e/data_map_hot_path_health/data_map_snapshot.json'
        )
        is False
    )
    assert format_selection.is_json_allowed('system/kernel.schema.json') is True
    assert format_selection.is_json_allowed('system/routing.schema.json') is True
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
    assert format_paths.is_tool_bound_prefix('.config/ci/tool.yaml') is True
    assert format_paths.is_tool_bound_prefix('openspec/config.yaml') is True
    assert format_paths.is_tool_bound_prefix('docs/ci/tool.yaml') is False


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


def test_evidence_storage_format_policy_is_loaded() -> None:
    assert format_policy_state.EVIDENCE_STORAGE_APPEND_ONLY_FORMAT == 'jsonl'
    assert format_policy_state.EVIDENCE_STORAGE_LARGE_JSONL_BYTES == 1_000_000
    assert format_policy_state.EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS == 200
    assert format_policy_state.EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES == 200_000
    assert 'orjson' in format_policy_state.EVIDENCE_STORAGE_PARSER_DEPENDENCY_POLICY
    assert 'append-only facts' in format_policy_state.EVIDENCE_STORAGE_PROJECTION_RULE
    assert any('profile' in item for item in format_policy_state.EVIDENCE_STORAGE_ORJSON_GATE)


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
                '[yaml]',
                'prefixes = ["docs/"]',
                '',
                '[xml]',
                'prefixes = ["schemas/"]',
                '',
                '[ini]',
                'prefixes = ["config/"]',
                '',
                '[tool]',
                'prefixes = [".config/"]',
                '',
                '[txt]',
                'prefixes = ["docs/"]',
                'allowed_files = ["docs/special.txt"]',
                '',
                '[extensions]',
                'disallowed = [".ndjson"]',
                '',
                '[runtime]',
                'log_prefixes = ["var/"]',
                'jsonl_prefixes = ["var/"]',
                '',
                '[evidence_storage]',
                'append_only_format = "jsonl"',
                'large_jsonl_bytes = 42',
                'tail_sample_rows = 7',
                'tail_sample_bytes = 2048',
                'parser_dependency_policy = "stdlib first"',
                'projection_rule = "project only after repeated query evidence"',
                'orjson_gate = ["benchmark"]',
                '',
                '[files.disallowed]',
                '"old.yaml" = "use toml"',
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
    module = importlib.reload(format_policy_state)
    try:
        assert {'.example.yml'} == module.ROOT_ALLOWED_FILES
        assert {'docs/'} == module.TXT_PREFIXES
        assert {'docs/special.txt'} == module.TXT_ALLOWED_FILES
        assert {'.ndjson'} == module.DISALLOWED_EXTENSIONS
        assert module.DISALLOWED_FILES == {'old.yaml': 'use toml'}
        assert module.EVIDENCE_STORAGE_LARGE_JSONL_BYTES == 42
        assert module.EVIDENCE_STORAGE_ORJSON_GATE == ('benchmark',)
        assert {'resources/custom.json'} == module.JSON_ALLOWED_FILES
        assert {'schemas/'} == module.JSON_ALLOWED_PREFIXES
        assert module.DISALLOWED_JSON == {'old.json': 'use toml'}
        assert module.EXT_ALLOWLIST['.yaml'] == {'docs/'}
    finally:
        monkeypatch.delenv('DI_EFFECT_FORMAT_SELECTION_POLICY_PATH', raising=False)
        importlib.reload(module)
