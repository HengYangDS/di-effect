"""DEC implementation-link registry consistency checks.

Responsibility: configure tooling/process decision implementation-link validation.
Usage: invoked by ``di-effect docs check quality dec-code-links``.
Boundary: DEC registry configuration only; shared runtime lives in docs.quality.decisions.decision_code_links.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.decisions.decision_code_links import DecisionCodeLinkSpec
from di_effect_tooling.docs.quality.decisions.decision_code_links import run_decision_code_links
from di_effect_tooling.docs.quality.decisions.record_family.contract import DEC_METADATA_SPEC

# ============================================================================
# Types and Constants
# ============================================================================

DEC_CODE_LINK_SPEC = DecisionCodeLinkSpec(
    prefix=DEC_METADATA_SPEC.prefix,
    registry_path=DEC_METADATA_SPEC.code_links_path,
    accepted_root=DEC_METADATA_SPEC.accepted_root,
    forward_heading='## DEC to Implementation Mapping',
    reverse_heading='## Implementation to DEC Mapping',
    reverse_path_label='Implementation Path',
    end_heading='## Maintenance Notes',
    display_name='DEC implementation links',
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run DEC implementation-link registry validation."""
    return run_decision_code_links(args, spec=DEC_CODE_LINK_SPEC)
