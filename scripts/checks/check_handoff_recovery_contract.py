#!/usr/bin/env python
"""Validate handoff recovery contract artifact integrity.

Exit codes:
  0: contract valid
  1: contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFF_RECOVERY_CONTRACT_JSON
from di_effect_tooling.repo.collaboration_artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CONTRACT_PATH = Path(HANDOFF_RECOVERY_CONTRACT_JSON)
EXPECTED_SCHEMA_VERSION = 1
DEFAULT_HANDOFF_ROOT = Path(SESSION_HANDOFF_REPORTS_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _load_contract(path: Path) -> Optional[Dict[str, object]]:
    """Load contract payload from one JSON file."""
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _latest_batch_id(*, root: Path, handoff_root_rel: Path) -> str:
    """Return latest batch id from handoff root directories."""
    handoff_root = handoff_root_rel if handoff_root_rel.is_absolute() else (root / handoff_root_rel)
    if not handoff_root.is_dir():
        return ''
    batches = sorted(path.name for path in handoff_root.iterdir() if path.is_dir())
    return batches[-1] if batches else ''


def _validate_integrity_flags(payload: Dict[str, object], issues: List[str]) -> None:
    """Validate booleans under integrity section."""
    integrity = payload.get('integrity')
    if not isinstance(integrity, dict):
        issues.append('field "integrity" must be an object.')
        return
    required_flags = (
        'all_required_files_present',
        'status_values_valid',
        'manifest_entries_resolve',
        'manifest_matches_session_file_count',
        'tier_counts_consistent',
    )
    for key in required_flags:
        value = integrity.get(key)
        if value is not True:
            issues.append('integrity flag must be true: {0}'.format(key))


def _validate_required_files(payload: Dict[str, object], issues: List[str]) -> None:
    """Validate required file records."""
    records = payload.get('required_files')
    if not isinstance(records, list) or not records:
        issues.append('field "required_files" must be a non-empty array.')
        return
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            issues.append('required_files[{0}] must be an object.'.format(index))
            continue
        if record.get('exists') is not True:
            path = record.get('path', '<unknown>')
            issues.append('required file missing: {0}'.format(path))


def _validate_manifest(payload: Dict[str, object], issues: List[str]) -> None:
    """Validate manifest section counts and tier totals."""
    manifest = payload.get('manifest')
    if not isinstance(manifest, dict):
        issues.append('field "manifest" must be an object.')
        return
    session_count = manifest.get('session_count')
    if not isinstance(session_count, int) or session_count <= 0:
        issues.append('field "manifest.session_count" must be a positive integer.')
    tier_counts = manifest.get('tier_counts')
    if not isinstance(tier_counts, dict):
        issues.append('field "manifest.tier_counts" must be an object.')
        return
    total = 0
    for key in ('A', 'B', 'C', 'unknown'):
        value = tier_counts.get(key)
        if not isinstance(value, int) or value < 0:
            issues.append('field "manifest.tier_counts.{0}" must be >= 0 integer.'.format(key))
            continue
        total += value
    if isinstance(session_count, int) and total != session_count:
        issues.append(
            'manifest tier total mismatch: tiers={0} session_count={1}'.format(total, session_count)
        )


def _validate_document_signals(payload: Dict[str, object], issues: List[str]) -> None:
    """Validate markdown-derived signals from document section."""
    documents = payload.get('documents')
    if not isinstance(documents, dict):
        issues.append('field "documents" must be an object.')
        return

    context = documents.get('context_synthesis')
    if not isinstance(context, dict):
        issues.append('field "documents.context_synthesis" must be an object.')
    else:
        if context.get('all_sections_present') is not True:
            issues.append('context synthesis required sections are incomplete.')

    abstraction = documents.get('session_intent_abstraction')
    if not isinstance(abstraction, dict):
        issues.append('field "documents.session_intent_abstraction" must be an object.')
    else:
        if abstraction.get('has_table_header') is not True:
            issues.append('session_intent_abstraction table header missing.')

    matrix = documents.get('session_intent_matrix')
    if not isinstance(matrix, dict):
        issues.append('field "documents.session_intent_matrix" must be an object.')
    else:
        if matrix.get('has_table_header') is not True:
            issues.append('session_intent_matrix table header missing.')


def _validate_latest_batch(payload: Dict[str, object], *, root: Path, issues: List[str]) -> None:
    """Validate batch id points to latest handoff batch."""
    batch = payload.get('batch')
    if not isinstance(batch, dict):
        issues.append('field "batch" must be an object.')
        return
    batch_id = str(batch.get('id', '')).strip()
    handoff_root_raw = str(batch.get('handoff_root', '')).strip()
    handoff_root_rel = Path(handoff_root_raw) if handoff_root_raw else DEFAULT_HANDOFF_ROOT
    latest = _latest_batch_id(root=root, handoff_root_rel=handoff_root_rel)
    if not batch_id:
        issues.append('field "batch.id" must be non-empty.')
    elif latest and batch_id != latest:
        issues.append('batch id is not latest: contract={0} latest={1}'.format(batch_id, latest))


def _is_empty_contract_payload(payload: Dict[str, object]) -> bool:
    """Return whether payload encodes the no-batch handoff state."""
    batch = payload.get('batch')
    manifest = payload.get('manifest')
    sessions = payload.get('sessions')
    required_files = payload.get('required_files')
    if (
        not isinstance(batch, dict)
        or not isinstance(manifest, dict)
        or not isinstance(sessions, dict)
    ):
        return False
    if not isinstance(required_files, list) or required_files:
        return False
    if str(batch.get('id', '')).strip():
        return False
    if manifest.get('session_count') != 0 or sessions.get('file_count') != 0:
        return False
    tier_counts = manifest.get('tier_counts')
    if not isinstance(tier_counts, dict):
        return False
    return all(tier_counts.get(key) == 0 for key in ('A', 'B', 'C', 'unknown'))


def _collect_issues(payload: Dict[str, object], *, root: Path) -> List[str]:
    """Collect contract validation issues."""
    issues: List[str] = []
    if payload.get('schema_version') != EXPECTED_SCHEMA_VERSION:
        issues.append(
            'schema_version mismatch: expected={0} got={1}'.format(
                EXPECTED_SCHEMA_VERSION,
                payload.get('schema_version'),
            )
        )
    generated_at = payload.get('generated_at_utc')
    if not isinstance(generated_at, str) or not generated_at.strip():
        issues.append('field "generated_at_utc" must be a non-empty string.')

    batch = payload.get('batch')
    handoff_root_rel = DEFAULT_HANDOFF_ROOT
    if isinstance(batch, dict):
        handoff_root_raw = str(batch.get('handoff_root', '')).strip()
        if handoff_root_raw:
            handoff_root_rel = Path(handoff_root_raw)
    if _latest_batch_id(root=root, handoff_root_rel=handoff_root_rel) == '':
        if not _is_empty_contract_payload(payload):
            issues.append(
                'handoff recovery contract must encode the empty state when no handoff batches exist.'
            )
        return issues

    _validate_required_files(payload, issues)
    _validate_manifest(payload, issues)
    _validate_document_signals(payload, issues)
    _validate_integrity_flags(payload, issues)
    _validate_latest_batch(payload, root=root, issues=issues)
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    contract_path = root / CONTRACT_PATH
    payload = _load_contract(contract_path)
    if payload is None:
        emit_line('Handoff recovery contract missing or invalid JSON: {0}'.format(CONTRACT_PATH))
        emit_line('Run: python -m scripts.maintenance.generate_handoff_recovery_contract')
        return 1
    issues = _collect_issues(payload, root=root)
    if issues:
        emit_line('Handoff recovery contract check failed:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        return 1
    emit_line('Handoff recovery contract check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
