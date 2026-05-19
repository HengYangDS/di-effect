"""Declarative policy validation-suite models.

Responsibility: define reusable in-memory suite specs for policy contract validation.
Usage: construct suites in surface-specific policy checks, then execute them with `execution`.
Boundary: immutable suite declarations only; no validation, policy loading, or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.alignment import AlignmentRule
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.expected import (
    ExpectedValueRule,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.sequences import FirstItemRule

# ============================================================================
# Public API
# ============================================================================


@frozen
class MappingValidationSuite:
    """Declarative mapping-payload validation suite."""

    expected_value_rules: Sequence[ExpectedValueRule]
    first_item_rules: Sequence[FirstItemRule]
    alignment_rules: Sequence[AlignmentRule]
