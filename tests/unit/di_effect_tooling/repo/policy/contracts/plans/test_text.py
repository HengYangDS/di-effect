"""Tests for text policy contract validation plans."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.contracts.payloads.text import TextPayloadSpec
from di_effect_tooling.repo.policy.contracts.plans.text import TextValidationPlan
from di_effect_tooling.repo.policy.contracts.plans.text import collect_text_validation_plan_issues
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.markers import MarkerRule
from di_effect_tooling.repo.policy.contracts.validation.suites.text import TextValidationSuite

# ============================================================================
# Tests
# ============================================================================


def test_collect_text_validation_plan_issues_loads_and_validates_sources(tmp_path: Path) -> None:
    path = tmp_path / 'hook.py'
    path.write_text('present_marker()\n', encoding='utf-8')
    plan = TextValidationPlan(
        payload_specs=(
            TextPayloadSpec(
                key='hook',
                required_paths=(Path('hook.py'),),
                optional_paths=(),
                missing_label='hook',
            ),
        ),
        suite=TextValidationSuite(
            marker_rules=(
                MarkerRule(
                    content_key='hook',
                    label='hook',
                    required_markers=('missing_marker',),
                ),
            )
        ),
    )

    assert collect_text_validation_plan_issues(tmp_path, plan) == [
        'hook missing marker: missing_marker',
    ]


def test_collect_text_validation_plan_issues_preserves_missing_source_issue(
    tmp_path: Path,
) -> None:
    plan = TextValidationPlan(
        payload_specs=(
            TextPayloadSpec(
                key='hook',
                required_paths=(Path('.githooks/pre-commit'),),
                optional_paths=(),
                missing_label='hook',
            ),
        ),
        suite=TextValidationSuite(
            marker_rules=(
                MarkerRule(
                    content_key='hook',
                    label='hook',
                    required_markers=('marker',),
                ),
            )
        ),
    )

    assert collect_text_validation_plan_issues(tmp_path, plan) == [
        'missing hook: .githooks/pre-commit',
    ]
