"""ADR/code-link registry consistency checks.

Responsibility: configure architecture-decision implementation-link validation.
Usage: invoked by ``di-effect docs check quality adr-code-links``.
Boundary: ADR registry configuration only; shared runtime lives in docs.quality.decisions.decision_code_links.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.quality.decisions.decision_code_links import DecisionCodeLinkSpec
from di_effect_tooling.docs.quality.decisions.decision_code_links import run_decision_code_links

# ============================================================================
# Types and Constants
# ============================================================================

ADR_CODE_LINK_SPEC = DecisionCodeLinkSpec(
    prefix='ADR',
    registry_path=Path('docs/adr/adr-code-links.md'),
    accepted_root=Path('docs/adr/accepted'),
    forward_heading='## ADR to Code Mapping',
    reverse_heading='## Code to ADR Mapping',
    reverse_path_label='Code Path',
    end_heading='## Maintenance Notes',
    display_name='ADR code links',
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run ADR/code-link registry validation."""
    return run_decision_code_links(args, spec=ADR_CODE_LINK_SPEC)
