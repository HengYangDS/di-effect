"""Tests for di_effect_tooling.repo._branch_naming_common."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo._branch_naming_common as _branch_naming_common

# ============================================================================
# Tests
# ============================================================================


def test_normalize_branch_name_strips_tracking_prefixes() -> None:
    assert (
        _branch_naming_common.normalize_branch_name(' refs/heads/origin/task/demo ') == 'task/demo'
    )


def test_normalize_branch_prefix_canonicalizes_one_branch_role_prefix() -> None:
    assert (
        _branch_naming_common.normalize_branch_prefix(
            ' refs/heads/task/ ', label='naming.task_prefix'
        )
        == 'task/'
    )


def test_has_branch_prefix_requires_non_empty_suffix() -> None:
    assert _branch_naming_common.has_branch_prefix('refs/heads/task/demo', 'task/') is True
    assert _branch_naming_common.has_branch_prefix('task/', 'task/') is False


def test_resolve_branch_role_suffix_defaults_and_rejects_nested_suffixes() -> None:
    assert (
        _branch_naming_common.resolve_branch_role_suffix(
            '',
            prefix='integration/',
            default_value='dev',
            empty_message='branch must be non-empty',
            missing_suffix_message='branch must include a suffix',
            invalid_pattern_message='branches must use integration/* naming',
            allow_nested_suffix=False,
        )
        == 'dev'
    )
    with pytest.raises(ValueError, match='integration/\\* naming'):
        _branch_naming_common.resolve_branch_role_suffix(
            'integration/dev/topic',
            prefix='integration/',
            empty_message='branch must be non-empty',
            missing_suffix_message='branch must include a suffix',
            invalid_pattern_message='branches must use integration/* naming',
            allow_nested_suffix=False,
        )


def test_branch_name_slug_projects_branch_for_filesystem_paths() -> None:
    assert _branch_naming_common.branch_name_slug('task/demo') == 'task-demo'
