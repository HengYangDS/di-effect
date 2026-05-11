"""CI pipeline execution-boundary scanner.

Responsibility: validate Docker-gate enforcement markers across CI pipeline entrypoint modules.
Usage: import from execution-boundary orchestration or focused CI surface tests.
Boundary: CI source reads and marker validation only; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as boundary_policy
from di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.sources.python import (
    collect_package_relative_import_paths,
)
from di_effect_tooling.repo.policy.contracts.payloads.text import TextPayloadSpec
from di_effect_tooling.repo.policy.contracts.plans.text import TextValidationPlan
from di_effect_tooling.repo.policy.contracts.plans.text import collect_text_validation_plan_issues
from di_effect_tooling.repo.policy.contracts.validation.suites.rules.markers import MarkerRule
from di_effect_tooling.repo.policy.contracts.validation.suites.text import TextValidationSuite

# ============================================================================
# Types and Constants
# ============================================================================

_RUN_CI_PIPELINE = 'run-ci-pipeline'

# ============================================================================
# Public API
# ============================================================================


def collect_ci_pipeline_boundary_issues(root: Path) -> List[str]:
    """Validate CI pipeline docker-boundary enforcement markers."""
    return collect_text_validation_plan_issues(root, _ci_pipeline_marker_plan(root))


# ============================================================================
# Private Helpers
# ============================================================================


def _ci_pipeline_marker_plan(root: Path) -> TextValidationPlan:
    path = root / boundary_policy.CI_PIPELINE_PATH
    helper_paths = collect_package_relative_import_paths(root, path) if path.is_file() else ()
    return TextValidationPlan(
        payload_specs=(
            TextPayloadSpec(
                key=_RUN_CI_PIPELINE,
                required_paths=(boundary_policy.CI_PIPELINE_PATH,),
                optional_paths=helper_paths,
                missing_label='script',
            ),
        ),
        suite=_ci_pipeline_marker_suite(),
    )


def _ci_pipeline_marker_suite() -> TextValidationSuite:
    return TextValidationSuite(
        marker_rules=(
            MarkerRule(
                content_key=_RUN_CI_PIPELINE,
                label='run_ci_pipeline',
                required_markers=boundary_policy.CI_PIPELINE_REQUIRED_MARKERS,
            ),
        )
    )
