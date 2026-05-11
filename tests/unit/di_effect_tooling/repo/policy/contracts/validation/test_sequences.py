"""Tests for reusable policy contract sequence validation helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.contracts.validation.sequences import collect_first_item_issues

# ============================================================================
# Tests
# ============================================================================


def test_collect_first_item_issues_accepts_matching_first_item() -> None:
    issues = collect_first_item_issues(
        {'commands': ['gate', 'test']},
        label='profile',
        field='commands',
        expected_item='gate',
    )

    assert issues == []


def test_collect_first_item_issues_reports_mismatch() -> None:
    issues = collect_first_item_issues(
        {'commands': ['test']},
        label='profile',
        field='commands',
        expected_item='gate',
    )

    assert issues == ["profile first commands entry must be 'gate', got 'test'"]
