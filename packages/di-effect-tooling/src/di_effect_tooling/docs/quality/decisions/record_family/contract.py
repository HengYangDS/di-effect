"""ADR/DEC decision-record family contracts.

Responsibility: declare one canonical contract for every primary decision-record family.
Usage: imported by ADR/DEC metadata, artifact, code-link, and integrity checks.
Boundary: static family configuration only; validation runtimes live in sibling modules.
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
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec

# ============================================================================
# Types and Constants
# ============================================================================

_COMMON_REQUIRED_FIELDS = (
    'Decision Makers',
    'Status',
    'Decision Date',
    'Decision Version',
    'Decision Change Date',
    'Record Review Date',
    'Scope',
    'Reference map',
)

ADR_METADATA_SPEC = DecisionRecordMetadataSpec(
    prefix='ADR',
    root=Path('docs/adr'),
    accepted_root=Path('docs/adr/accepted'),
    archive_root=Path('docs/adr/archive'),
    readme_path=Path('docs/adr/README.md'),
    index_path=Path('docs/adr/adr-index.md'),
    dependency_map_path=Path('docs/adr/adr-dependency-map.md'),
    code_links_path=Path('docs/adr/adr-code-links.md'),
    template_root=Path('docs/adr/templates'),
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
DEC_METADATA_SPEC = DecisionRecordMetadataSpec(
    prefix='DEC',
    root=Path('docs/dec'),
    accepted_root=Path('docs/dec/accepted'),
    archive_root=Path('docs/dec/archive'),
    readme_path=Path('docs/dec/README.md'),
    index_path=Path('docs/dec/dec-index.md'),
    dependency_map_path=Path('docs/dec/dec-dependency-map.md'),
    code_links_path=Path('docs/dec/dec-code-links.md'),
    template_root=Path('docs/dec/templates'),
    required_fields=_COMMON_REQUIRED_FIELDS,
    frontmatter_required_fields=CANONICAL_DECISION_FRONTMATTER_FIELDS,
    frontmatter_nonempty_fields=CANONICAL_DECISION_FRONTMATTER_NONEMPTY_FIELDS,
    frontmatter_allowed_fields=CANONICAL_DECISION_FRONTMATTER_FIELDS,
    readme_covers_all_records=False,
)

ADR_DECISION_FAMILY = DecisionRecordFamilySpec(
    metadata=ADR_METADATA_SPEC,
    index_replace_after='## Index\n',
    index_insert_before='---\n\n## Reading Order',
    dependency_map_replace_after='By ADR:\n',
    dependency_map_insert_before='[ref-1]:',
)
DEC_DECISION_FAMILY = DecisionRecordFamilySpec(
    metadata=DEC_METADATA_SPEC,
    index_replace_after='## Index\n',
    index_insert_before='---\n\n## Reading Order',
    dependency_map_replace_after='## Reference Map\n',
    dependency_map_insert_before='---\n\n## Maintenance Notes',
)
DECISION_RECORD_FAMILIES = (ADR_DECISION_FAMILY, DEC_DECISION_FAMILY)
DECISION_RECORD_METADATA_SPECS = tuple(family.metadata for family in DECISION_RECORD_FAMILIES)
