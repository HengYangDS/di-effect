"""Decision-record derived artifact synchronization.

Responsibility: orchestrate ADR/DEC generated artifact planning and synchronization.
Usage: invoked by ``di-effect docs check quality decision-artifacts``.
Boundary: artifact planning and filesystem writes only; concrete renderers live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.quality.decisions._frontmatter_schema import decision_frontmatter_fields
from di_effect_tooling.docs.quality.decisions.decision_automation.changelog import (
    DECISION_CHANGELOG_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.changelog import (
    DecisionLedgerEvent,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.changelog import (
    decision_ledger_events_from_records,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.changelog import (
    planned_changelog_update,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.family_artifacts import (
    planned_family_updates,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DECISION_GRAPH_PATH
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphRecord
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import decision_graph_edges
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import planned_graph_update
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DECISION_RECORD_MANIFEST_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DecisionManifestRecord,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    planned_manifest_update,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.models import (
    DecisionArtifactUpdate,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.models import DecisionRecord
from di_effect_tooling.docs.quality.decisions.decision_automation.projections.coverage import (
    DECISION_COVERAGE_MATRIX_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.projections.coverage import (
    planned_coverage_matrix_update,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    DECISION_FAMILY_REGISTRY_PATH,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.runtime.schema import append_json_schema_shape_errors

# ============================================================================
# Types and Constants
# ============================================================================

_HEADING_RE = re.compile(r'^#\s+(?P<id>[A-Z]+-\d{3}):\s+(?P<title>.+?)\s*$', re.MULTILINE)
_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
_DECISION_FAMILY_REGISTRY_SCHEMA_PATH = Path(
    'resources/schema/docos/decision-family-registry.schema.json'
)
_DECISION_RECORD_MANIFEST_SCHEMA_PATH = Path(
    'resources/schema/docos/decision-record-manifest.schema.json'
)
_DECISION_SCHEMA_PATHS = (
    _DECISION_FAMILY_REGISTRY_SCHEMA_PATH,
    _DECISION_RECORD_MANIFEST_SCHEMA_PATH,
)
_SCHEMA_VALIDATION_ERRORS = (OSError, RuntimeError, TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run decision-record derived artifact validation or synchronization."""
    root = repo_root()
    update = bool(getattr(args, 'update_derived', False))
    artifact_updates, findings = plan_decision_artifact_updates()
    if not update:
        findings.extend(_planned_update_findings(root, artifact_updates))
    if update and not findings:
        apply_decision_artifact_updates(artifact_updates)
        detail = f'{len(artifact_updates)} derived artifact(s) updated; {_artifact_precheck_summary(root, artifact_updates)}'
        return emit_findings('Decision artifacts', [], success_detail=detail)
    return emit_findings(
        'Decision artifacts',
        findings,
        success_detail=f'{_artifact_precheck_summary(root, artifact_updates)}; ADR/DEC indexes and dependency maps are synchronized',
        hint='Run `di-effect docs check quality decision-artifacts --update-derived`.',
    )


def sync_decision_artifacts() -> List[Path]:
    """Synchronize all derived ADR/DEC artifacts and return changed paths."""
    artifact_updates, findings = plan_decision_artifact_updates()
    if findings:
        raise RuntimeError('\n'.join(findings))
    apply_decision_artifact_updates(artifact_updates)
    return [update.path for update in artifact_updates]


def plan_decision_artifact_updates(
    record_overrides: Optional[Dict[Path, str]] = None,
    record_deletions: Sequence[Path] = (),
    *,
    root: Optional[Path] = None,
) -> Tuple[List[DecisionArtifactUpdate], List[str]]:
    """Return derived decision artifact writes without mutating the filesystem."""
    root = repo_root() if root is None else root
    updates: List[DecisionArtifactUpdate] = []
    findings: List[str] = _schema_artifact_findings(root)
    all_records: List[DecisionRecord] = []
    families = decision_record_families(root)
    for spec in families:
        records = _records(
            root,
            spec.metadata,
            record_overrides=record_overrides,
            record_deletions=record_deletions,
        )
        all_records.extend(records)
        family_updates, family_findings = planned_family_updates(root, spec, records)
        updates.extend(family_updates)
        findings.extend(family_findings)
    graph_records = [_graph_record(record) for record in all_records]
    graph_update, graph_findings = planned_graph_update(root, graph_records)
    if graph_update is not None:
        updates.append(
            DecisionArtifactUpdate(
                path=graph_update.path,
                before=graph_update.before,
                after=graph_update.after,
            )
        )
    findings.extend(graph_findings)
    coverage_update = planned_coverage_matrix_update(
        root,
        all_records,
        decision_graph_edges(root, graph_records),
    )
    if coverage_update.after != coverage_update.before:
        updates.append(coverage_update)
    manifest_update = planned_manifest_update(
        root,
        families,
        [_manifest_record(record) for record in all_records],
    )
    findings.extend(_generated_manifest_schema_findings(root, manifest_update.after))
    if manifest_update.after != manifest_update.before:
        updates.append(
            DecisionArtifactUpdate(
                path=manifest_update.path,
                before=manifest_update.before,
                after=manifest_update.after,
            )
        )
    changelog_update = planned_changelog_update(root, all_records)
    if changelog_update.after != changelog_update.before:
        updates.append(changelog_update)
    return updates, findings


def decision_graph_records(
    *,
    root: Optional[Path] = None,
    record_overrides: Optional[Dict[Path, str]] = None,
) -> List[DecisionGraphRecord]:
    """Return decision records in the generated graph shape without rendering artifacts."""
    active_root = repo_root() if root is None else root
    records: List[DecisionRecord] = []
    for spec in decision_record_families(active_root):
        records.extend(_records(active_root, spec.metadata, record_overrides=record_overrides))
    return [_graph_record(record) for record in sorted(records, key=lambda item: item.record_id)]


def decision_records(
    *,
    root: Optional[Path] = None,
    record_overrides: Optional[Dict[Path, str]] = None,
) -> List[DecisionRecord]:
    """Return parsed ADR/DEC primary records in generated-artifact shape."""
    active_root = repo_root() if root is None else root
    records: List[DecisionRecord] = []
    for spec in decision_record_families(active_root):
        records.extend(_records(active_root, spec.metadata, record_overrides=record_overrides))
    return sorted(records, key=lambda item: item.record_id)


def decision_ledger_events(
    *,
    root: Optional[Path] = None,
    record_overrides: Optional[Dict[Path, str]] = None,
) -> List[DecisionLedgerEvent]:
    """Return normalized ADR/DEC ledger events from primary records."""
    active_root = repo_root() if root is None else root
    records: List[DecisionRecord] = []
    for spec in decision_record_families(active_root):
        records.extend(_records(active_root, spec.metadata, record_overrides=record_overrides))
    return decision_ledger_events_from_records(records, root=active_root)


def apply_decision_artifact_updates(updates: Sequence[DecisionArtifactUpdate]) -> None:
    """Apply precomputed derived artifact writes."""
    for update in updates:
        if update.after != update.before:
            update.path.parent.mkdir(parents=True, exist_ok=True)
            write_text(update.path, update.after, encoding='utf-8', newline='\n')


# ============================================================================
# Private Helpers
# ============================================================================


def _planned_update_findings(
    root: Path,
    updates: Sequence[DecisionArtifactUpdate],
) -> List[str]:
    findings: List[str] = []
    for update in updates:
        rel = _format_path(root, update.path)
        if update.path.name.endswith('-index.md'):
            findings.append(f'{rel}: generated decision index is out of date')
        elif update.path.name.endswith('-dependency-map.md'):
            findings.append(f'{rel}: generated dependency map is out of date')
        elif update.path == root / DECISION_GRAPH_PATH:
            findings.append(f'{rel}: generated decision graph is out of date')
        elif update.path == root / DECISION_CHANGELOG_PATH:
            findings.append(f'{rel}: generated decision changelog is out of date')
        elif update.path == root / DECISION_COVERAGE_MATRIX_PATH:
            findings.append(f'{rel}: generated decision coverage matrix is out of date')
        elif update.path == root / DECISION_RECORD_MANIFEST_PATH:
            findings.append(f'{rel}: generated decision manifest is out of date')
        elif update.path.name == 'README.md':
            findings.append(f'{rel}: generated decision family summary is out of date')
        else:
            findings.append(f'{rel}: generated decision artifact is out of date')
    return findings


def _schema_artifact_findings(root: Path) -> List[str]:
    findings: List[str] = []
    for path in _DECISION_SCHEMA_PATHS:
        if not (root / path).is_file():
            findings.append(f'{path.as_posix()}: missing decision machine-schema contract')
    findings.extend(
        _loaded_payload_schema_findings(
            root,
            payload_path=DECISION_FAMILY_REGISTRY_PATH,
            schema_path=_DECISION_FAMILY_REGISTRY_SCHEMA_PATH,
            loader=lambda path: load_toml_mapping(path, encoding='utf-8'),
            payload_label='decision-family registry',
        )
    )
    return findings


def _generated_manifest_schema_findings(root: Path, manifest_text: str) -> List[str]:
    if not (root / _DECISION_RECORD_MANIFEST_SCHEMA_PATH).is_file():
        return []
    try:
        payload = json.loads(manifest_text)
    except _SCHEMA_VALIDATION_ERRORS as exc:
        return [
            '{}: cannot parse generated decision-record manifest: {}'.format(
                DECISION_RECORD_MANIFEST_PATH.as_posix(),
                exc,
            )
        ]
    return _schema_payload_findings(
        root,
        payload_path=DECISION_RECORD_MANIFEST_PATH,
        schema_path=_DECISION_RECORD_MANIFEST_SCHEMA_PATH,
        payload=payload,
    )


def _loaded_payload_schema_findings(
    root: Path,
    *,
    payload_path: Path,
    schema_path: Path,
    loader: Callable[[Path], object],
    payload_label: str,
) -> List[str]:
    if not (root / schema_path).is_file():
        return []
    full_payload_path = root / payload_path
    if not full_payload_path.is_file():
        return [f'{payload_path.as_posix()}: missing {payload_label}']
    try:
        payload = loader(full_payload_path)
    except _SCHEMA_VALIDATION_ERRORS as exc:
        return [f'{payload_path.as_posix()}: cannot parse {payload_label}: {exc}']
    return _schema_payload_findings(
        root,
        payload_path=payload_path,
        schema_path=schema_path,
        payload=payload,
    )


def _schema_payload_findings(
    root: Path,
    *,
    payload_path: Path,
    schema_path: Path,
    payload: object,
) -> List[str]:
    try:
        schema = load_json_mapping(root / schema_path, encoding='utf-8')
    except _SCHEMA_VALIDATION_ERRORS as exc:
        return [f'{schema_path.as_posix()}: cannot parse decision machine-schema contract: {exc}']
    errors: List[str] = []
    append_json_schema_shape_errors(
        payload,
        schema,
        '$',
        errors,
        required_property_messages=True,
    )
    return [
        '{}: schema violation: {}'.format(payload_path.as_posix(), message) for message in errors
    ]


def _artifact_precheck_summary(
    root: Path,
    updates: Sequence[DecisionArtifactUpdate],
) -> str:
    if not updates:
        return 'precheck: no artifact drift'
    counts: Dict[str, int] = {}
    for update in updates:
        kind = _artifact_kind(root, update.path)
        counts[kind] = counts.get(kind, 0) + 1
    return 'precheck: {}'.format(', '.join(f'{key}={counts[key]}' for key in sorted(counts)))


def _artifact_kind(root: Path, path: Path) -> str:
    if path.name == 'README.md':
        return 'family-summary'
    if path.name.endswith('-index.md'):
        return 'index'
    if path.name.endswith('-dependency-map.md'):
        return 'dependency-map'
    if path == root / DECISION_GRAPH_PATH:
        return 'graph'
    if path == root / DECISION_CHANGELOG_PATH:
        return 'changelog'
    if path == root / DECISION_COVERAGE_MATRIX_PATH:
        return 'coverage-matrix'
    if path == root / DECISION_RECORD_MANIFEST_PATH:
        return 'manifest'
    return 'other'


def _records(
    root: Path,
    spec: DecisionRecordMetadataSpec,
    *,
    record_overrides: Optional[Dict[Path, str]] = None,
    record_deletions: Sequence[Path] = (),
) -> List[DecisionRecord]:
    overrides = record_overrides or {}
    deleted = {path.resolve() for path in record_deletions}
    records = [
        _parse_record(path, text=overrides.get(path.resolve()) or overrides.get(path))
        for path in _primary_files(root, spec, overrides=overrides, deleted=tuple(deleted))
    ]
    return sorted(records, key=lambda item: item.record_id)


def _primary_files(
    root: Path,
    spec: DecisionRecordMetadataSpec,
    *,
    overrides: Dict[Path, str],
    deleted: Sequence[Path],
) -> List[Path]:
    files = set((root / spec.accepted_root).glob(f'{spec.prefix.lower()}-*.md'))
    files.update((root / spec.archive_root).glob(f'{spec.prefix.lower()}-*.md'))
    override_files = _override_primary_files(root, spec, overrides)
    override_resolved = {path.resolve() for path in override_files}
    files.update(override_files)
    deleted_set = {path.resolve() for path in deleted}
    return sorted(
        path
        for path in files
        if path.resolve() not in deleted_set
        and (path.is_file() or path.resolve() in override_resolved)
    )


def _override_primary_files(
    root: Path,
    spec: DecisionRecordMetadataSpec,
    overrides: Dict[Path, str],
) -> List[Path]:
    paths: List[Path] = []
    roots = ((root / spec.accepted_root).resolve(), (root / spec.archive_root).resolve())
    for path in overrides:
        resolved = path.resolve()
        if any(resolved.parent == family_root for family_root in roots):
            paths.append(path)
    return paths


def _parse_record(path: Path, *, text: Optional[str] = None) -> DecisionRecord:
    record_text = text if text is not None else read_text(path, encoding='utf-8')
    heading = _HEADING_RE.search(record_text)
    if heading is None:
        message = f'{path.as_posix()}: missing decision-record heading'
        raise RuntimeError(message)
    frontmatter = decision_frontmatter_fields(record_text)
    fields = _metadata_fields(record_text)
    return DecisionRecord(
        record_id=heading.group('id'),
        title=heading.group('title'),
        status=_normalize_status(frontmatter.get('status', '')),
        decision_version=frontmatter.get('decision_version', ''),
        decision_changed=frontmatter.get('decision_changed', ''),
        record_reviewed=frontmatter.get('record_reviewed', ''),
        path=path,
        text=record_text,
        scope=fields.get('Scope', ''),
        supersedes=frontmatter.get('supersedes', ''),
        superseded_by=frontmatter.get('superseded_by', ''),
    )


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _graph_record(record: DecisionRecord) -> DecisionGraphRecord:
    return DecisionGraphRecord(
        record_id=record.record_id,
        status=record.status,
        decision_changed=record.decision_changed,
        path=record.path,
        text=record.text,
        supersedes=record.supersedes,
        superseded_by=record.superseded_by,
    )


def _manifest_record(record: DecisionRecord) -> DecisionManifestRecord:
    return DecisionManifestRecord(
        record_id=record.record_id,
        title=record.title,
        status=record.status,
        decision_version=record.decision_version,
        decision_changed=record.decision_changed,
        record_reviewed=record.record_reviewed,
        path=record.path,
        text=record.text,
        supersedes=record.supersedes,
        superseded_by=record.superseded_by,
    )


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
