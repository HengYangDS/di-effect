"""Policy step catalog composition.

Responsibility: Assemble the full policy catalog from semantic step slices.
Usage: Imported by step builders that need the canonical static step list.
Boundary: Compose slice modules only; keep individual step definitions elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_tooling.repo.policy.catalog.model.context import PolicyStep
from di_effect_tooling.repo.policy.catalog.model.context import PolicyStepContext
from di_effect_tooling.repo.policy.catalog.slices.docs import build_docs_and_reporting_steps
from di_effect_tooling.repo.policy.catalog.slices.foundation import build_foundation_steps
from di_effect_tooling.repo.policy.catalog.slices.governance import build_governance_steps

# ============================================================================
# Private Helpers
# ============================================================================


def _build_base_steps(context: PolicyStepContext) -> List[PolicyStep]:
    steps: List[PolicyStep] = []
    steps.extend(build_foundation_steps(context))
    steps.extend(build_governance_steps(context))
    steps.extend(
        build_docs_and_reporting_steps(
            docs_root_value=context['docs_root_value'],
            ssot_scan_targets=context['ssot_scan_targets'],
            ssot_scan_targets_file=context.get('ssot_scan_targets_file'),
            adr_targets=context['adr_targets'],
            adr_targets_file=context.get('adr_targets_file'),
            dec_targets=context['dec_targets'],
            dec_targets_file=context.get('dec_targets_file'),
            markdown_targets_for_checks=context['markdown_targets_for_checks'],
            markdown_targets_file=context.get('markdown_targets_file'),
            mermaid_command=context['mermaid_command'],
        )
    )
    return steps
