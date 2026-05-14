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
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    require_decision_record_metadata_spec,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run DEC implementation-link registry validation."""
    return run_decision_code_links(args, spec=decision_code_link_spec())


def decision_code_link_spec() -> DecisionCodeLinkSpec:
    """Return the DEC implementation-link spec from the tracked family registry."""
    return _code_link_spec()


# ============================================================================
# Private Helpers
# ============================================================================


def _code_link_spec() -> DecisionCodeLinkSpec:
    metadata = require_decision_record_metadata_spec('DEC')
    return DecisionCodeLinkSpec(
        prefix=metadata.prefix,
        registry_path=metadata.code_links_path,
        accepted_root=metadata.accepted_root,
        forward_heading='## DEC to Implementation Mapping',
        reverse_heading='## Implementation to DEC Mapping',
        reverse_path_label='Implementation Path',
        end_heading='## Maintenance Notes',
        display_name='DEC implementation links',
    )
