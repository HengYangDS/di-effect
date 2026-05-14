"""DEC metadata and index consistency checks.

Responsibility: configure tooling/process decision-record metadata validation.
Usage: invoked by ``di-effect docs check quality dec-metadata``.
Boundary: DEC rule configuration only; shared runtime lives in docs.quality.decisions.decision_records.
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

DEC_METADATA_SPEC = DecisionRecordMetadataSpec(
    prefix='DEC',
    root=Path('docs/dec'),
    accepted_root=Path('docs/dec/accepted'),
    archive_root=Path('docs/dec/archive'),
    readme_path=Path('docs/dec/README.md'),
    index_path=Path('docs/dec/dec-index.md'),
    dependency_map_path=Path('docs/dec/dec-dependency-map.md'),
    required_fields=(
        'Decision Makers',
        'Status',
        'Decision Date',
        'Decision Version',
        'Decision Change Date',
        'Record Review Date',
        'Scope',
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
    """Run DEC metadata validation over the selected DEC surface."""
    return run_decision_record_metadata(args, spec=DEC_METADATA_SPEC, title='DEC metadata')
