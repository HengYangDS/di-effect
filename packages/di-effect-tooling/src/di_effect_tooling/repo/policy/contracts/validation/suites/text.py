"""Declarative text validation-suite models.

Responsibility: define reusable in-memory suite specs for loaded text surface validation.
Usage: construct suites in source-surface checks, then execute them with `execution`.
Boundary: immutable suite declarations only; no validation, source reads, or policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence

from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.markers import MarkerRule

# ============================================================================
# Public API
# ============================================================================


@frozen
class TextValidationSuite:
    """Declarative text-surface validation suite."""

    marker_rules: Sequence[MarkerRule]
