"""Tests for declarative policy validation-suite execution."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.contracts.validation.suites.execution import (
    collect_mapping_suite_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.execution import (
    collect_text_suite_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.model import MappingValidationSuite
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.alignment import AlignmentRule
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.expected import (
    ExpectedValueRule,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.markers import MarkerRule
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.sequences import FirstItemRule
from di_effect_tooling.repo.policy.contracts.validation.suites.text import TextValidationSuite

# ============================================================================
# Tests
# ============================================================================


def test_collect_mapping_suite_issues_executes_declared_rules() -> None:
    suite = MappingValidationSuite(
        expected_value_rules=(
            ExpectedValueRule(
                payload_key='policy',
                expected={'mode': 'blocking'},
                label='policy.toml',
            ),
        ),
        first_item_rules=(
            FirstItemRule(
                payload_key='profile',
                label='profile.toml',
                field='commands',
                expected_item='gate',
            ),
        ),
        alignment_rules=(
            AlignmentRule(
                reference_key='policy',
                target_key='profile',
                reference_label='policy.toml',
                target_label='profile.toml',
                keys=('auto_push',),
            ),
        ),
    )

    issues = collect_mapping_suite_issues(
        {
            'policy': {'mode': 'advisory', 'auto_push': False},
            'profile': {'commands': ['test'], 'auto_push': True},
        },
        suite,
    )

    assert issues == [
        "policy.toml mismatch: mode='advisory', expected 'blocking'",
        "profile.toml first commands entry must be 'gate', got 'test'",
        'profile.toml mismatch vs policy.toml: auto_push=True, expected False',
    ]


def test_collect_mapping_suite_issues_skips_unloaded_payloads() -> None:
    suite = MappingValidationSuite(
        expected_value_rules=(
            ExpectedValueRule(
                payload_key='missing',
                expected={'mode': 'blocking'},
                label='missing.toml',
            ),
        ),
        first_item_rules=(),
        alignment_rules=(
            AlignmentRule(
                reference_key='policy',
                target_key='missing',
                reference_label='policy.toml',
                target_label='missing.toml',
                keys=('auto_push',),
            ),
        ),
    )

    assert collect_mapping_suite_issues({'policy': {'auto_push': False}}, suite) == []


def test_collect_text_suite_issues_executes_marker_rules() -> None:
    issues = collect_text_suite_issues(
        {'hook': ['alpha', 'beta marker']},
        TextValidationSuite(
            marker_rules=(
                MarkerRule(
                    content_key='hook',
                    label='hook',
                    required_markers=('marker', 'missing'),
                ),
            )
        ),
    )

    assert issues == ['hook missing marker: missing']
