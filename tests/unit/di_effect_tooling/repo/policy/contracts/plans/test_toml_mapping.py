"""Tests for TOML mapping policy contract validation plans."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.contracts.payloads.toml import TomlPayloadSpec
from di_effect_tooling.repo.policy.contracts.plans.toml_mapping import TomlMappingValidationPlan
from di_effect_tooling.repo.policy.contracts.plans.toml_mapping import (
    collect_toml_mapping_plan_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.model import MappingValidationSuite
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.expected import (
    ExpectedValueRule,
)
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_collect_toml_mapping_plan_issues_loads_and_validates_payloads(tmp_path: Path) -> None:
    path = tmp_path / 'policy.toml'
    write_toml_text_file(path, 'mode = "advisory"\n')
    plan = TomlMappingValidationPlan(
        payload_specs=(
            TomlPayloadSpec(
                key='policy',
                rel_path=Path('policy.toml'),
                missing_label='demo policy',
                parse_label='demo policy',
            ),
        ),
        suite=MappingValidationSuite(
            expected_value_rules=(
                ExpectedValueRule(
                    payload_key='policy',
                    expected={'mode': 'blocking'},
                    label='policy.toml',
                ),
            ),
            first_item_rules=(),
            alignment_rules=(),
        ),
    )

    assert collect_toml_mapping_plan_issues(tmp_path, plan) == [
        "policy.toml mismatch: mode='advisory', expected 'blocking'",
    ]


def test_collect_toml_mapping_plan_issues_preserves_missing_payload_issue(
    tmp_path: Path,
) -> None:
    plan = TomlMappingValidationPlan(
        payload_specs=(
            TomlPayloadSpec(
                key='policy',
                rel_path=Path('missing.toml'),
                missing_label='demo policy',
                parse_label='demo policy',
            ),
        ),
        suite=MappingValidationSuite(
            expected_value_rules=(
                ExpectedValueRule(
                    payload_key='policy',
                    expected={'mode': 'blocking'},
                    label='policy.toml',
                ),
            ),
            first_item_rules=(),
            alignment_rules=(),
        ),
    )

    assert collect_toml_mapping_plan_issues(tmp_path, plan) == [
        f'missing demo policy: {(tmp_path / "missing.toml").as_posix()}',
    ]
