"""TOML mapping contract validation plans.

Responsibility: compose declared TOML payload sources with mapping validation suites.
Usage: import from policy checks that should expose one plan declaration per governed surface.
Boundary: TOML payload loading plus in-memory suite execution only; no CLI or command behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.policy.contracts.payloads.toml import TomlPayloadSpec
from di_effect_tooling.repo.policy.contracts.payloads.toml import load_toml_payloads
from di_effect_tooling.repo.policy.contracts.payloads.toml import loaded_payload_mapping
from di_effect_tooling.repo.policy.contracts.validation.suites.execution import (
    collect_mapping_suite_issues,
)
from di_effect_tooling.repo.policy.contracts.validation.suites.model import MappingValidationSuite

# ============================================================================
# Public API
# ============================================================================


@frozen
class TomlMappingValidationPlan:
    """File-backed TOML mapping validation plan."""

    payload_specs: Sequence[TomlPayloadSpec]
    suite: MappingValidationSuite


def collect_toml_mapping_plan_issues(
    root: Path,
    plan: TomlMappingValidationPlan,
) -> List[str]:
    """Load declared TOML payloads and return suite validation issues."""
    loaded, issues = load_toml_payloads(root, plan.payload_specs)
    issues.extend(
        collect_mapping_suite_issues(
            loaded_payload_mapping(loaded),
            plan.suite,
        )
    )
    return issues
