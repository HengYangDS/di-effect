"""Declarative policy validation-suite execution helpers.

Responsibility: execute in-memory policy validation suites over already loaded payloads.
Usage: import from policy checks that should declare rules instead of hand-writing validation flow.
Boundary: pure validation orchestration only; no filesystem, policy loading, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_tooling.repo.policy.contracts.validation.mappings import collect_alignment_issues
from di_effect_tooling.repo.policy.contracts.validation.mappings import (
    collect_expected_value_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.markers import (
    collect_required_marker_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.sequences import collect_first_item_issues
from di_effect_tooling.repo.policy.contracts.validation.suites.model import MappingValidationSuite
from di_effect_tooling.repo.policy.contracts.validation.suites.text import TextValidationSuite

# ============================================================================
# Public API
# ============================================================================


def collect_mapping_suite_issues(
    payloads: Mapping[str, Dict[str, object]],
    suite: MappingValidationSuite,
) -> List[str]:
    """Return validation issues for one declared mapping-payload suite."""
    issues: List[str] = []
    for rule in suite.expected_value_rules:
        payload = payloads.get(rule.payload_key)
        if payload is None:
            continue
        issues.extend(
            collect_expected_value_issues(
                payload,
                expected=rule.expected,
                label=rule.label,
            )
        )
    for rule in suite.first_item_rules:
        payload = payloads.get(rule.payload_key)
        if payload is None:
            continue
        issues.extend(
            collect_first_item_issues(
                payload,
                label=rule.label,
                field=rule.field,
                expected_item=rule.expected_item,
            )
        )
    for rule in suite.alignment_rules:
        reference = payloads.get(rule.reference_key)
        target = payloads.get(rule.target_key)
        if reference is None or target is None:
            continue
        issues.extend(
            collect_alignment_issues(
                reference,
                target,
                reference_label=rule.reference_label,
                target_label=rule.target_label,
                keys=rule.keys,
            )
        )
    return issues


def collect_text_suite_issues(
    contents: Mapping[str, Sequence[str]],
    suite: TextValidationSuite,
) -> List[str]:
    """Return validation issues for one declared text-surface suite."""
    issues: List[str] = []
    for rule in suite.marker_rules:
        content_set = contents.get(rule.content_key)
        if content_set is None:
            continue
        issues.extend(
            collect_required_marker_issues(
                rule.label,
                content_set,
                rule.required_markers,
            )
        )
    return issues
