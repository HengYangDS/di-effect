"""DEC implementation-link registry consistency checks.

Responsibility: configure tooling/process decision implementation-link validation.
Usage: invoked by ``di-effect docs check quality dec-code-links``.
Boundary: DEC registry configuration only; shared runtime lives in docs.quality.decisions.decision_code_links.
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

DEC_CODE_LINK_SPEC = DecisionCodeLinkSpec(
    prefix='DEC',
    registry_path=Path('docs/dec/dec-code-links.md'),
    accepted_root=Path('docs/dec/accepted'),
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
