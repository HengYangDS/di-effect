"""Tests for reusable policy contract mapping validation helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.contracts.validation.mappings import collect_alignment_issues
from di_effect_tooling.repo.policy.contracts.validation.mappings import (
    collect_expected_value_issues,
)

# ============================================================================
# Tests
# ============================================================================


def test_collect_expected_value_issues_reports_stable_message() -> None:
    issues = collect_expected_value_issues(
        {'mode': 'advisory'},
        expected={'mode': 'blocking'},
        label='demo policy',
    )

    assert issues == ["demo policy mismatch: mode='advisory', expected 'blocking'"]


def test_collect_alignment_issues_reports_reference_drift() -> None:
    issues = collect_alignment_issues(
        {'auto_push': False},
        {'auto_push': True},
        target_label='profile.toml',
        reference_label='git.toml',
        keys=('auto_push',),
    )

    assert issues == [
        'profile.toml mismatch vs git.toml: auto_push=True, expected False',
    ]
