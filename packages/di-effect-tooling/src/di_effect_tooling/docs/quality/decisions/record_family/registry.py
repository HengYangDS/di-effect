"""Decision-record family registry loading.

Responsibility: project the tracked ADR/DEC family registry into typed tooling contracts.
Usage: imported by decision-record authoring, generated-artifact, and quality runtimes.
Boundary: registry parsing and contract projection only; record scanning lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.docs.quality.decisions._frontmatter_schema import (
    CANONICAL_DECISION_FRONTMATTER_FIELDS,
)
from di_effect_tooling.docs.quality.decisions._frontmatter_schema import (
    CANONICAL_DECISION_FRONTMATTER_NONEMPTY_FIELDS,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_FAMILY_REGISTRY_PATH = Path('docs/_meta/decision_families.toml')
DECISION_FAMILY_REGISTRY_SCHEMA_VERSION = 1
EXPECTED_DECISION_FAMILY_PREFIXES = ('ADR', 'DEC')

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
_FAMILY_REQUIRED_FIELD_EXTRAS = {
    'ADR': ('Priority', 'Constraints'),
    'DEC': (),
}
_REQUIRED_ROW_KEYS = (
    'id',
    'prefix',
    'root',
    'accepted_root',
    'archive_root',
    'readme_path',
    'index_path',
    'dependency_map_path',
    'code_links_path',
    'template_root',
    'template_path',
    'authority_surface',
    'authority_boundary',
    'index_replace_after',
    'index_insert_before',
    'dependency_map_replace_after',
    'dependency_map_insert_before',
)
_SEQUENCE_ROW_KEYS = (
    'required_fields',
    'metadata_field_order',
    'authority_terms',
    'cross_family_reference_roles',
)

# ============================================================================
# Public API
# ============================================================================


def decision_family_registry_path(root: Optional[Path] = None) -> Path:
    """Return the tracked decision-family registry path for ``root``."""
    active_root = repo_root() if root is None else root
    return active_root / DECISION_FAMILY_REGISTRY_PATH


def decision_family_registry_rows(root: Optional[Path] = None) -> Tuple[Dict[str, object], ...]:
    """Return normalized decision-family registry rows."""
    path = decision_family_registry_path(root)
    if not path.is_file():
        return _fallback_registry_rows()
    payload = load_toml_mapping(path, encoding='utf-8')
    return tuple(dict(row) for row in mapping_sequence(payload.get('families')))


def decision_record_families(root: Optional[Path] = None) -> Tuple[DecisionRecordFamilySpec, ...]:
    """Return typed decision-record family specs loaded from the tracked registry."""
    return tuple(_family_spec_from_row(row) for row in decision_family_registry_rows(root))


def decision_metadata_field_order(prefix: str, root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return the canonical body metadata field order for one decision family."""
    row = _row_for_prefix(prefix, decision_family_registry_rows(root))
    return tuple(string_sequence(row.get('metadata_field_order'))) if row else ()


def decision_authority_terms(prefix: str, root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return registered authority terms for one decision family."""
    row = _row_for_prefix(prefix, decision_family_registry_rows(root))
    return tuple(string_sequence(row.get('authority_terms'))) if row else ()


def decision_forbidden_fields(prefix: str, root: Optional[Path] = None) -> Tuple[str, ...]:
    """Return registered forbidden body metadata fields for one decision family."""
    row = _row_for_prefix(prefix, decision_family_registry_rows(root))
    return tuple(string_sequence(row.get('forbidden_fields'))) if row else ()


def decision_cross_family_reference_roles(
    prefix: str,
    root: Optional[Path] = None,
) -> Tuple[str, ...]:
    """Return registered cross-family reference roles for one decision family."""
    row = _row_for_prefix(prefix, decision_family_registry_rows(root))
    return tuple(string_sequence(row.get('cross_family_reference_roles'))) if row else ()


def decision_family_registry_findings(root: Path) -> List[str]:
    """Return validation findings for the tracked decision-family registry."""
    path = decision_family_registry_path(root)
    if not path.is_file():
        return [f'{DECISION_FAMILY_REGISTRY_PATH}: missing decision-family registry']
    try:
        payload = load_toml_mapping(path, encoding='utf-8')
    except Exception as exc:  # noqa: BLE001
        return [f'{DECISION_FAMILY_REGISTRY_PATH}: cannot parse decision-family registry: {exc}']
    findings: List[str] = []
    version = payload.get('schema_version')
    if version != DECISION_FAMILY_REGISTRY_SCHEMA_VERSION:
        findings.append(
            f'{DECISION_FAMILY_REGISTRY_PATH}: schema_version must be {DECISION_FAMILY_REGISTRY_SCHEMA_VERSION}'
        )
    rows = tuple(dict(row) for row in mapping_sequence(payload.get('families')))
    if not rows:
        findings.append(f'{DECISION_FAMILY_REGISTRY_PATH}: families table must not be empty')
        return findings
    findings.extend(_row_shape_findings(rows))
    prefixes = tuple(_row_text(row, 'prefix').upper() for row in rows)
    if prefixes != EXPECTED_DECISION_FAMILY_PREFIXES:
        findings.append(
            '{}: family prefix order must be {}; got {}'.format(
                DECISION_FAMILY_REGISTRY_PATH,
                ', '.join(EXPECTED_DECISION_FAMILY_PREFIXES),
                ', '.join(prefixes) or '<none>',
            )
        )
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


def _family_spec_from_row(row: Mapping[str, object]) -> DecisionRecordFamilySpec:
    metadata = DecisionRecordMetadataSpec(
        prefix=_row_text(row, 'prefix').upper(),
        root=Path(_row_text(row, 'root')),
        accepted_root=Path(_row_text(row, 'accepted_root')),
        archive_root=Path(_row_text(row, 'archive_root')),
        readme_path=Path(_row_text(row, 'readme_path')),
        index_path=Path(_row_text(row, 'index_path')),
        dependency_map_path=Path(_row_text(row, 'dependency_map_path')),
        code_links_path=Path(_row_text(row, 'code_links_path')),
        template_root=Path(_row_text(row, 'template_root')),
        authority_surface=_row_text(row, 'authority_surface'),
        authority_boundary=_row_text(row, 'authority_boundary'),
        required_fields=tuple(string_sequence(row.get('required_fields'))),
        frontmatter_required_fields=CANONICAL_DECISION_FRONTMATTER_FIELDS,
        frontmatter_nonempty_fields=CANONICAL_DECISION_FRONTMATTER_NONEMPTY_FIELDS,
        frontmatter_allowed_fields=CANONICAL_DECISION_FRONTMATTER_FIELDS,
        readme_covers_all_records=False,
    )
    return DecisionRecordFamilySpec(
        metadata=metadata,
        index_replace_after=_row_text(row, 'index_replace_after'),
        index_insert_before=_row_text(row, 'index_insert_before'),
        dependency_map_replace_after=_row_text(row, 'dependency_map_replace_after'),
        dependency_map_insert_before=_row_text(row, 'dependency_map_insert_before'),
    )


def _row_shape_findings(rows: Sequence[Mapping[str, object]]) -> List[str]:
    findings: List[str] = []
    prefixes: List[str] = []
    ids: List[str] = []
    for index, row in enumerate(rows, start=1):
        label = f'{DECISION_FAMILY_REGISTRY_PATH}: families[{index}]'
        for key in _REQUIRED_ROW_KEYS:
            if not _row_text(row, key):
                findings.append(f'{label} missing required key {key}')
        for key in _SEQUENCE_ROW_KEYS:
            if not string_sequence(row.get(key)):
                findings.append(f'{label} must declare non-empty {key}')
        prefix = _row_text(row, 'prefix').upper()
        family_id = _row_text(row, 'id').lower()
        prefixes.append(prefix)
        ids.append(family_id)
        findings.extend(_field_contract_findings(label, prefix, row))
    findings.extend(_unique_value_findings('family id', ids))
    findings.extend(_unique_value_findings('family prefix', prefixes))
    return findings


def _field_contract_findings(
    label: str,
    prefix: str,
    row: Mapping[str, object],
) -> List[str]:
    fields = tuple(string_sequence(row.get('required_fields')))
    order = tuple(string_sequence(row.get('metadata_field_order')))
    findings: List[str] = []
    for field in _COMMON_REQUIRED_FIELDS:
        if field not in fields:
            findings.append(f'{label} missing shared required field {field}')
    allowed = set(_COMMON_REQUIRED_FIELDS)
    allowed.update(_FAMILY_REQUIRED_FIELD_EXTRAS.get(prefix, ()))
    extra = sorted(set(fields) - allowed)
    if extra:
        findings.append(
            '{} declares unregistered family-specific required fields: {}'.format(
                label,
                ', '.join(extra),
            )
        )
    for field in fields:
        if field not in order:
            findings.append(f'{label} metadata_field_order missing {field}')
    return findings


def _unique_value_findings(label: str, values: Sequence[str]) -> List[str]:
    findings: List[str] = []
    seen = set()
    for value in values:
        if value in seen:
            findings.append(f'{DECISION_FAMILY_REGISTRY_PATH}: duplicate {label}')
        seen.add(value)
    return findings


def _row_for_prefix(
    prefix: str,
    rows: Sequence[Mapping[str, object]],
) -> Optional[Mapping[str, object]]:
    normalized = str(prefix or '').strip().upper()
    for row in rows:
        if _row_text(row, 'prefix').upper() == normalized:
            return row
    return None


def _row_text(row: Mapping[str, object], key: str) -> str:
    return str(row.get(key, '') or '').strip()


def _fallback_registry_rows() -> Tuple[Dict[str, object], ...]:
    """Return built-in rows for isolated tests without a repo registry file."""
    return (
        {
            'id': 'adr',
            'prefix': 'ADR',
            'root': 'docs/adr',
            'accepted_root': 'docs/adr/accepted',
            'archive_root': 'docs/adr/archive',
            'readme_path': 'docs/adr/README.md',
            'index_path': 'docs/adr/adr-index.md',
            'dependency_map_path': 'docs/adr/adr-dependency-map.md',
            'code_links_path': 'docs/adr/adr-code-links.md',
            'template_root': 'docs/adr/templates',
            'template_path': 'docs/adr/templates/adr-template.md',
            'authority_surface': 'Architecture authority',
            'authority_boundary': 'Architecture invariants, runtime semantics, package ontology, and contracts.',
            'index_replace_after': '## Index\n',
            'index_insert_before': '---\n\n## Reading Order',
            'dependency_map_replace_after': 'By ADR:\n',
            'dependency_map_insert_before': '[ref-1]:',
            'required_fields': (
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
            'metadata_field_order': (
                'Decision Makers',
                'Priority',
                'Status',
                'Decision Date',
                'Decision Version',
                'Decision Change Date',
                'Record Review Date',
                'Supersedes',
                'Superseded By',
                'Scope',
                'Constraints',
                'Reference map',
            ),
            'authority_terms': ('architecture', 'runtime', 'package', 'kernel', 'contract'),
            'forbidden_fields': (),
            'cross_family_reference_roles': (
                'constrains',
                'depends-on',
                'governs',
                'implements',
                'references',
                'supersedes',
            ),
        },
        {
            'id': 'dec',
            'prefix': 'DEC',
            'root': 'docs/dec',
            'accepted_root': 'docs/dec/accepted',
            'archive_root': 'docs/dec/archive',
            'readme_path': 'docs/dec/README.md',
            'index_path': 'docs/dec/dec-index.md',
            'dependency_map_path': 'docs/dec/dec-dependency-map.md',
            'code_links_path': 'docs/dec/dec-code-links.md',
            'template_root': 'docs/dec/templates',
            'template_path': 'docs/dec/templates/dec-template.md',
            'authority_surface': 'Tooling and process authority',
            'authority_boundary': 'Tooling, process, projection, collaboration, and command-plane choices.',
            'index_replace_after': '## Index\n',
            'index_insert_before': '---\n\n## Reading Order',
            'dependency_map_replace_after': '## Reference Map\n',
            'dependency_map_insert_before': '---\n\n## Maintenance Notes',
            'required_fields': _COMMON_REQUIRED_FIELDS,
            'metadata_field_order': (
                'Decision Makers',
                'Status',
                'Decision Date',
                'Decision Version',
                'Decision Change Date',
                'Record Review Date',
                'Supersedes',
                'Superseded By',
                'Scope',
                'Reference map',
            ),
            'authority_terms': ('tooling', 'process', 'governance', 'workflow', 'registry'),
            'forbidden_fields': ('Priority', 'Constraints'),
            'cross_family_reference_roles': (
                'constrains',
                'depends-on',
                'governs',
                'implements',
                'references',
                'supersedes',
            ),
        },
    )
