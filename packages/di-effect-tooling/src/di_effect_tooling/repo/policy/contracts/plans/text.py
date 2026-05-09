"""Text contract validation plans.

Responsibility: compose declared text payload sources with text validation suites.
Usage: import from policy checks that should expose one plan declaration per text surface.
Boundary: text payload loading plus in-memory suite execution only; no CLI or command behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.policy.contracts.payloads.text import TextPayloadSpec
from di_effect_tooling.repo.policy.contracts.payloads.text import load_text_payloads
from di_effect_tooling.repo.policy.contracts.payloads.text import loaded_text_payload_mapping
from di_effect_tooling.repo.policy.contracts.validation.suites.execution import (
    collect_text_suite_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.text import TextValidationSuite

# ============================================================================
# Public API
# ============================================================================


@frozen
class TextValidationPlan:
    """File-backed text validation plan."""

    payload_specs: Sequence[TextPayloadSpec]
    suite: TextValidationSuite


def collect_text_validation_plan_issues(
    root: Path,
    plan: TextValidationPlan,
) -> List[str]:
    """Load declared text payloads and return suite validation issues."""
    loaded, issues = load_text_payloads(root, plan.payload_specs)
    issues.extend(
        collect_text_suite_issues(
            loaded_text_payload_mapping(loaded),
            plan.suite,
        )
    )
    return issues
