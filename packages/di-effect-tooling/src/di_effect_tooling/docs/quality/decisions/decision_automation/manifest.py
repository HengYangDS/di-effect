"""Decision-record machine manifest rendering.

Responsibility: render a normalized ADR/DEC manifest from primary decision records and family
registry rows.
Usage: imported by decision artifact synchronization.
Boundary: derived JSON projection only; primary authority remains in records and registry files.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Sequence

from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordFamilySpec
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    DECISION_FAMILY_REGISTRY_PATH,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    decision_cross_family_reference_roles,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    decision_family_registry_rows,
)
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_RECORD_MANIFEST_PATH = Path('docs/_meta/decision_record_manifest.json')
_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
_RECORD_ID_RE = re.compile(r'\b(?P<prefix>[A-Z]+)-(?P<number>\d{3})\b')

# ============================================================================
# Public API
# ============================================================================


class DecisionManifestUpdate(NamedTuple):
    """Planned update for the generated decision-record manifest."""

    path: Path
    before: str
    after: str


class DecisionManifestRecord(NamedTuple):
    """Primary decision-record fields projected into the machine manifest."""

    record_id: str
    title: str
    status: str
    decision_version: str
    decision_changed: str
    record_reviewed: str
    path: Path
    text: str
    supersedes: str
    superseded_by: str


def planned_manifest_update(
    root: Path,
    families: Sequence[DecisionRecordFamilySpec],
    records: Sequence[DecisionManifestRecord],
) -> DecisionManifestUpdate:
    """Return the generated decision-record manifest update."""
    path = root / DECISION_RECORD_MANIFEST_PATH
    before = read_text(path, encoding='utf-8') if path.is_file() else ''
    after = render_decision_manifest(root, families, records)
    return DecisionManifestUpdate(path=path, before=before, after=after)


def render_decision_manifest(
    root: Path,
    families: Sequence[DecisionRecordFamilySpec],
    records: Sequence[DecisionManifestRecord],
) -> str:
    """Render the normalized machine manifest for all decision records."""
    rows = decision_family_registry_rows(root)
    payload = {
        'schema_version': 1,
        'registry_path': DECISION_FAMILY_REGISTRY_PATH.as_posix(),
        'manifest_path': DECISION_RECORD_MANIFEST_PATH.as_posix(),
        'families': _family_payloads(root, families, records, rows),
        'records': _record_payloads(root, records),
    }
    return dump_json_mapping(payload, indent=2, sort_keys=True) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _family_payloads(
    root: Path,
    families: Sequence[DecisionRecordFamilySpec],
    records: Sequence[DecisionManifestRecord],
    registry_rows: Sequence[Dict[str, object]],
) -> List[Dict[str, object]]:
    rows_by_prefix = {str(row.get('prefix', '')).upper(): row for row in registry_rows}
    payloads: List[Dict[str, object]] = []
    for family in families:
        metadata = family.metadata
        row = rows_by_prefix.get(metadata.prefix, {})
        family_records = [
            record for record in records if _record_prefix(record.record_id) == metadata.prefix
        ]
        payloads.append(
            {
                'id': str(row.get('id') or metadata.prefix.lower()),
                'prefix': metadata.prefix,
                'root': metadata.root.as_posix(),
                'accepted_root': metadata.accepted_root.as_posix(),
                'archive_root': metadata.archive_root.as_posix(),
                'readme_path': metadata.readme_path.as_posix(),
                'index_path': _optional_path_text(metadata.index_path),
                'dependency_map_path': _optional_path_text(metadata.dependency_map_path),
                'code_links_path': metadata.code_links_path.as_posix(),
                'template_root': str(row.get('template_root') or metadata.template_root.as_posix()),
                'template_path': str(row.get('template_path') or ''),
                'authority_surface': str(
                    row.get('authority_surface') or metadata.authority_surface
                ),
                'authority_boundary': str(
                    row.get('authority_boundary') or metadata.authority_boundary
                ),
                'index_replace_after': str(row.get('index_replace_after') or ''),
                'index_insert_before': str(row.get('index_insert_before') or ''),
                'dependency_map_replace_after': str(row.get('dependency_map_replace_after') or ''),
                'dependency_map_insert_before': str(row.get('dependency_map_insert_before') or ''),
                'records': {
                    'accepted': len(
                        [record for record in family_records if record.status == 'Accepted']
                    ),
                    'superseded': len(
                        [record for record in family_records if record.status == 'Superseded']
                    ),
                    'total': len(family_records),
                },
                'required_fields': list(metadata.required_fields),
                'metadata_field_order': string_sequence(row.get('metadata_field_order')),
                'authority_terms': string_sequence(row.get('authority_terms')),
                'forbidden_fields': string_sequence(row.get('forbidden_fields')),
                'cross_family_reference_roles': decision_cross_family_reference_roles(
                    metadata.prefix,
                    root,
                ),
            }
        )
    return payloads


def _record_payloads(
    root: Path,
    records: Sequence[DecisionManifestRecord],
) -> List[Dict[str, object]]:
    payloads: List[Dict[str, object]] = []
    for record in sorted(records, key=lambda item: item.record_id):
        fields = _metadata_fields(record.text)
        references = _record_references(record)
        family = _record_prefix(record.record_id).lower()
        payloads.append(
            {
                'id': record.record_id,
                'family': family,
                'prefix': _record_prefix(record.record_id),
                'title': record.title,
                'status': record.status,
                'version': record.decision_version,
                'decision_changed': record.decision_changed,
                'record_reviewed': record.record_reviewed,
                'path': _format_path(root, record.path),
                'registry_path': _registry_path(root, record.path),
                'scope': fields.get('Scope', ''),
                'reference_map': fields.get('Reference map', ''),
                'supersedes': _all_record_ids(record.supersedes),
                'superseded_by': _all_record_ids(record.superseded_by),
                'references': references,
                'cross_family_references': [
                    item for item in references if _record_prefix(item).lower() != family
                ],
            }
        )
    return payloads


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _record_references(record: DecisionManifestRecord) -> List[str]:
    refs = [item for item in _all_record_ids(record.text) if item != record.record_id]
    return sorted(set(refs))


def _all_record_ids(text: str) -> List[str]:
    return sorted(
        {
            '{}-{}'.format(match.group('prefix').upper(), match.group('number'))
            for match in _RECORD_ID_RE.finditer(str(text or ''))
        }
    )


def _record_prefix(record_id: str) -> str:
    return str(record_id or '').split('-', 1)[0].upper()


def _optional_path_text(path: object) -> str:
    if isinstance(path, Path):
        return path.as_posix()
    return ''


def _registry_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root / 'docs').as_posix()
    except ValueError:
        return _format_path(root, path)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
