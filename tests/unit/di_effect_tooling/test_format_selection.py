"""Tests for format selection helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.format import policy as format_selection

# ============================================================================
# Tests
# ============================================================================


def test_allowed_prefixes_for_extension_returns_copy():
    allowed = format_selection.allowed_prefixes_for_extension('.yaml')
    assert '.config/' in allowed
    allowed.remove('.config/')
    assert '.config/' in format_selection.allowed_prefixes_for_extension('.yaml')


def test_is_extension_allowed_respects_root_allowed_files():
    assert format_selection.is_extension_allowed('.readthedocs.yml', '.yml') is True


def test_is_extension_allowed_prefixes():
    assert format_selection.is_extension_allowed('.config/tools/tool.yaml', '.yaml') is True
    assert (
        format_selection.is_extension_allowed(
            'skills/di-effect-feature-delivery/agents/openai.yaml', '.yaml'
        )
        is True
    )
    assert format_selection.is_extension_allowed('docs/tool.yaml', '.yaml') is False


def test_is_json_allowed_file_and_prefix():
    assert format_selection.is_json_allowed('resources/locks/release.lock.json') is True
    assert format_selection.is_json_allowed('resources/schema/example.json') is True
    assert (
        format_selection.is_json_allowed('.config/tooling/automation/learning_sources.json')
        is False
    )
    assert format_selection.is_json_allowed('configs/example.json') is False


def test_is_tool_bound_prefix():
    assert format_selection.is_tool_bound_prefix('.config/ci/tool.yaml') is True
    assert format_selection.is_tool_bound_prefix('docs/ci/tool.yaml') is False
