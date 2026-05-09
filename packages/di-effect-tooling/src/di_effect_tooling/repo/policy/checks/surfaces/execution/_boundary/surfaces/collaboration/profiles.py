"""Collaboration-profile execution-boundary scanner.

Responsibility: validate git/control-plane profiles against hard execution-boundary contracts.
Usage: import from execution-boundary orchestration or focused collaboration-profile tests.
Boundary: TOML reads and declarative validation only; no git operations or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as boundary_policy
from di_effect_tooling.repo.policy.contracts.payloads.toml import TomlPayloadSpec
from di_effect_tooling.repo.policy.contracts.plans.toml_mapping import TomlMappingValidationPlan
from di_effect_tooling.repo.policy.contracts.plans.toml_mapping import (
    collect_toml_mapping_plan_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.model import MappingValidationSuite
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.alignment import AlignmentRule
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.expected import (
    ExpectedValueRule,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.sequences import FirstItemRule

# ============================================================================
# Types and Constants
# ============================================================================

_GIT_POLICY = 'git-policy'
_UNATTENDED_GIT_POLICY = 'unattended-git-policy'
_INTERACTIVE_PROFILE = 'interactive-profile'
_UNATTENDED_PROFILE = 'unattended-profile'

# ============================================================================
# Public API
# ============================================================================


def collect_unattended_git_policy_issues(root: Path) -> List[str]:
    """Validate unattended git policy against expected execution-boundary values."""
    return collect_toml_mapping_plan_issues(root, _unattended_git_policy_plan())


def collect_collaboration_profile_issues(root: Path) -> List[str]:
    """Validate collaboration profiles against execution-boundary contracts."""
    return collect_toml_mapping_plan_issues(root, _collaboration_profile_plan())


# ============================================================================
# Private Helpers
# ============================================================================


def _unattended_git_policy_spec() -> TomlPayloadSpec:
    return TomlPayloadSpec(
        key=_UNATTENDED_GIT_POLICY,
        rel_path=boundary_policy.UNATTENDED_GIT_POLICY_PATH,
        missing_label='unattended git policy',
        parse_label='unattended git policy',
    )


def _unattended_git_policy_plan() -> TomlMappingValidationPlan:
    return TomlMappingValidationPlan(
        payload_specs=(_unattended_git_policy_spec(),),
        suite=_unattended_git_policy_suite(),
    )


def _collaboration_profile_plan() -> TomlMappingValidationPlan:
    return TomlMappingValidationPlan(
        payload_specs=_profile_specs(),
        suite=_collaboration_profile_suite(),
    )


def _profile_specs() -> Tuple[TomlPayloadSpec, ...]:
    return (
        TomlPayloadSpec(
            key=_GIT_POLICY,
            rel_path=boundary_policy.GIT_POLICY_PATH,
            missing_label='collaboration git policy',
            parse_label='collaboration git policy',
        ),
        _unattended_git_policy_spec(),
        TomlPayloadSpec(
            key=_INTERACTIVE_PROFILE,
            rel_path=boundary_policy.INTERACTIVE_PROFILE_PATH,
            missing_label='interactive collaboration profile',
            parse_label='interactive collaboration profile',
        ),
        TomlPayloadSpec(
            key=_UNATTENDED_PROFILE,
            rel_path=boundary_policy.UNATTENDED_PROFILE_PATH,
            missing_label='unattended collaboration profile',
            parse_label='unattended collaboration profile',
        ),
    )


def _unattended_git_policy_suite() -> MappingValidationSuite:
    return MappingValidationSuite(
        expected_value_rules=(
            ExpectedValueRule(
                payload_key=_UNATTENDED_GIT_POLICY,
                expected=boundary_policy.UNATTENDED_POLICY_EXPECTED,
                label='unattended git policy',
            ),
        ),
        first_item_rules=(),
        alignment_rules=(),
    )


def _collaboration_profile_suite() -> MappingValidationSuite:
    shared_expected_rules = tuple(
        ExpectedValueRule(
            payload_key=spec.key,
            expected=boundary_policy.COLLABORATION_PROFILE_SHARED_EXPECTED,
            label=spec.rel_path.as_posix(),
        )
        for spec in _profile_specs()
    )
    return MappingValidationSuite(
        expected_value_rules=shared_expected_rules
        + tuple(_unattended_git_policy_suite().expected_value_rules),
        first_item_rules=(
            FirstItemRule(
                payload_key=_INTERACTIVE_PROFILE,
                label=boundary_policy.INTERACTIVE_PROFILE_PATH.as_posix(),
                field='pre_commit_commands',
                expected_item=boundary_policy.INTERACTIVE_PROFILE_REQUIRED_PRE_COMMIT_COMMAND,
            ),
            FirstItemRule(
                payload_key=_UNATTENDED_PROFILE,
                label=boundary_policy.UNATTENDED_PROFILE_PATH.as_posix(),
                field='pre_commit_commands',
                expected_item=boundary_policy.UNATTENDED_PROFILE_REQUIRED_PRE_COMMIT_COMMAND,
            ),
        ),
        alignment_rules=(
            AlignmentRule(
                reference_key=_UNATTENDED_GIT_POLICY,
                target_key=_UNATTENDED_PROFILE,
                reference_label=boundary_policy.UNATTENDED_GIT_POLICY_PATH.as_posix(),
                target_label=boundary_policy.UNATTENDED_PROFILE_PATH.as_posix(),
                keys=boundary_policy.COLLABORATION_PROFILE_UNATTENDED_ALIGNMENT_KEYS,
            ),
        ),
    )
