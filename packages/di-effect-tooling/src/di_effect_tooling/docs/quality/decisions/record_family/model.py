"""Decision-record family data contracts.

Responsibility: expose typed contracts for ADR/DEC family configuration.
Usage: imported by decision-record family registry and quality runtimes.
Boundary: type declarations only; concrete ADR/DEC family values live in the tracked registry.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

# ============================================================================
# Public API
# ============================================================================


class DecisionRecordMetadataSpec(NamedTuple):
    """Concrete decision-record metadata rules for one record family."""

    prefix: str
    root: Path
    accepted_root: Path
    archive_root: Path
    readme_path: Path
    index_path: Optional[Path]
    dependency_map_path: Optional[Path]
    code_links_path: Path
    template_root: Path
    authority_surface: str
    authority_boundary: str
    required_fields: Tuple[str, ...]
    frontmatter_required_fields: Tuple[str, ...]
    frontmatter_nonempty_fields: Tuple[str, ...]
    frontmatter_allowed_fields: Tuple[str, ...]
    readme_covers_all_records: bool


class DecisionRecordFamilySpec(NamedTuple):
    """Canonical generated-artifact placement rules for one decision-record family."""

    metadata: DecisionRecordMetadataSpec
    index_replace_after: str
    index_insert_before: str
    dependency_map_replace_after: str
    dependency_map_insert_before: str
