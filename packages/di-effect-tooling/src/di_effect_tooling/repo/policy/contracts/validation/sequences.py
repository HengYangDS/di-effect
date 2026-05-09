"""Sequence validation helpers for policy contracts.

Responsibility: validate ordered sequence obligations through core diagnostics.
Usage: import from profile and command-list contract checks.
Boundary: pure sequence validation only; no filesystem access, policy loading, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping

from di_effect_core.diagnostics.validation import issue as validation_issue
from di_effect_core.diagnostics.validation import validate_all
from di_effect_tooling.repo.policy.contracts.validation.issues import issue_messages

# ============================================================================
# Public API
# ============================================================================


def collect_first_item_issues(
    payload: Mapping[str, object],
    *,
    label: str,
    expected_item: object,
    field: str,
    code: str = 'policy-contract.first-item',
) -> List[str]:
    """Return issues for the first required item in one sequence field."""
    items = payload.get(field)
    if not isinstance(items, list):
        return [f'{label} {field} must be a list']
    if not items:
        return [f'{label} missing required {field} entry: {expected_item!r}']
    actual = items[0]
    report = validate_all(
        (
            (
                actual == expected_item,
                validation_issue(
                    f'{label} first {field} entry must be {expected_item!r}, got {actual!r}',
                    code=code,
                    key=field,
                    meta={
                        'surface': label,
                        'field': field,
                        'actual': actual,
                        'expected': expected_item,
                    },
                ),
            ),
        )
    )
    return issue_messages(report.issues)
