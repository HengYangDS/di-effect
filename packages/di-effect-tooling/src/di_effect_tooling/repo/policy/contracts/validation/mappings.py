"""Mapping-value validation helpers for policy contracts.

Responsibility: validate expected values and payload alignment through core diagnostics.
Usage: import from policy checks that compare TOML-derived mappings or projected state.
Boundary: pure mapping validation only; no filesystem access, policy loading, or command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.diagnostics.validation import ValidationIssue
from di_effect_core.diagnostics.validation import issue as validation_issue
from di_effect_core.diagnostics.validation import validate_all
from di_effect_tooling.repo.policy.contracts.validation.issues import issue_messages

# ============================================================================
# Public API
# ============================================================================


def collect_expected_value_issues(
    payload: Mapping[str, object],
    *,
    expected: Mapping[str, object],
    label: str,
    code: str = 'policy-contract.expected-value',
) -> List[str]:
    """Return mismatch messages for one expected-value contract."""
    return issue_messages(
        validate_all(_iter_expected_value_checks(payload, expected, label, code)).issues
    )


def collect_alignment_issues(
    reference: Mapping[str, object],
    target: Mapping[str, object],
    *,
    target_label: str,
    reference_label: str,
    keys: Sequence[str],
    code: str = 'policy-contract.mapping-alignment',
) -> List[str]:
    """Return mismatch messages for a target payload aligned against a reference payload."""
    return issue_messages(
        validate_all(
            _iter_alignment_checks(reference, target, target_label, reference_label, keys, code)
        ).issues
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_expected_value_checks(
    payload: Mapping[str, object],
    expected: Mapping[str, object],
    label: str,
    code: str,
) -> Iterable[Tuple[bool, ValidationIssue]]:
    for key, expected_value in expected.items():
        actual = payload.get(key)
        yield (
            actual == expected_value,
            validation_issue(
                f'{label} mismatch: {key}={actual!r}, expected {expected_value!r}',
                code=code,
                key=key,
                meta={
                    'surface': label,
                    'field': key,
                    'actual': actual,
                    'expected': expected_value,
                },
            ),
        )


def _iter_alignment_checks(
    reference: Mapping[str, object],
    target: Mapping[str, object],
    target_label: str,
    reference_label: str,
    keys: Sequence[str],
    code: str,
) -> Iterable[Tuple[bool, ValidationIssue]]:
    for key in keys:
        actual = target.get(key)
        expected = reference.get(key)
        yield (
            actual == expected,
            validation_issue(
                f'{target_label} mismatch vs {reference_label}: {key}={actual!r}, expected {expected!r}',
                code=code,
                key=key,
                meta={
                    'surface': target_label,
                    'reference': reference_label,
                    'field': key,
                    'actual': actual,
                    'expected': expected,
                },
            ),
        )
