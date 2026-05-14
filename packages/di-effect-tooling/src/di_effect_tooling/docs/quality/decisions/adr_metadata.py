"""ADR metadata and index consistency checks.

Responsibility: configure architecture-decision-record metadata validation.
Usage: invoked by ``di-effect docs check quality adr-metadata``.
Boundary: ADR rule configuration only; shared runtime lives in docs.quality.decisions.decision_records.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.quality.decisions._frontmatter_schema import (
    CANONICAL_DECISION_FRONTMATTER_FIELDS,
)
from di_effect_tooling.docs.quality.decisions._frontmatter_schema import (
    CANONICAL_DECISION_FRONTMATTER_NONEMPTY_FIELDS,
)
from di_effect_tooling.docs.quality.decisions.decision_records import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.decisions.decision_records import run_decision_record_metadata

# ============================================================================
# Types and Constants
# ============================================================================

ADR_METADATA_SPEC = DecisionRecordMetadataSpec(
    prefix='ADR',
    root=Path('docs/adr'),
    accepted_root=Path('docs/adr/accepted'),
    archive_root=Path('docs/adr/archive'),
    readme_path=Path('docs/adr/README.md'),
    index_path=Path('docs/adr/adr-index.md'),
    dependency_map_path=Path('docs/adr/adr-dependency-map.md'),
    required_fields=(
        'Decision Makers',
        'Priority',
        'Status',
        'Decision Date',
        'Decision Version',
        'Decision Change Date',
        'Record Review Date',
        'Scope',
        'Constraints',
        'Reference map',
    ),
    frontmatter_required_fields=CANONICAL_DECISION_FRONTMATTER_FIELDS,
    frontmatter_nonempty_fields=CANONICAL_DECISION_FRONTMATTER_NONEMPTY_FIELDS,
    frontmatter_allowed_fields=CANONICAL_DECISION_FRONTMATTER_FIELDS,
    readme_covers_all_records=False,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run ADR metadata validation over the selected ADR surface."""
    return run_decision_record_metadata(args, spec=ADR_METADATA_SPEC, title='ADR metadata')
