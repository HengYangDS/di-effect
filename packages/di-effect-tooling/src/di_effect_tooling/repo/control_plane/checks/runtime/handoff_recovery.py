"""Validate handoff recovery contract artifact integrity.

Exit codes:
  0: contract valid
  1: contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.repo.artifact_defaults import HANDOFF_RECOVERY_CONTRACT_JSON
from di_effect_tooling.repo.artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CONTRACT_PATH = Path(HANDOFF_RECOVERY_CONTRACT_JSON)
EXPECTED_SCHEMA_VERSION = 2
DEFAULT_HANDOFF_ROOT = Path(SESSION_HANDOFF_REPORTS_ROOT)

# ============================================================================
# Private Helpers
# ============================================================================


def _load_contract(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None
    return mapping_or_empty(payload)


def _mapping_field(payload: dict[str, object], key: str) -> dict[str, object]:
    value = payload.get(key)
    if not isinstance(value, MappingABC):
        return {}
    return mapping_or_empty(value)


def _require_mapping_field(
    payload: dict[str, object],
    key: str,
    issues: list[str],
    *,
    label: str,
) -> dict[str, object] | None:
    value = payload.get(key)
    if not isinstance(value, MappingABC):
        issues.append(f'field "{label}" must be an object.')
        return None
    return mapping_or_empty(value)


def _resolve_batch_dir(payload: dict[str, object], *, root: Path) -> Path | None:
    batch = _mapping_field(payload, 'batch')
    if not batch:
        return None
    path_raw = str(batch.get('path', '')).strip()
    if not path_raw:
        return None
    path = Path(path_raw)
    if not path.is_absolute():
        path = root / path
    return path


def _latest_batch_id(*, root: Path, handoff_root_rel: Path) -> str:
    handoff_root = handoff_root_rel if handoff_root_rel.is_absolute() else (root / handoff_root_rel)
    if not handoff_root.is_dir():
        return ''
    batches = sorted(path.name for path in handoff_root.iterdir() if path.is_dir())
    return batches[-1] if batches else ''


def _expect_string_list(
    payload: dict[str, object],
    key: str,
    issues: list[str],
    *,
    allow_empty: bool,
) -> list[str]:
    value = payload.get(key)
    if not isinstance(value, list):
        issues.append(f'field "{key}" must be an array of non-empty strings.')
        return []
    items: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            issues.append(f'field "{key}" must be an array of non-empty strings.')
            return []
        items.append(item.strip())
    if not allow_empty and not items:
        issues.append(f'field "{key}" must not be empty.')
    return items


def _normalize_evidence_ref(ref: str) -> str:
    normalized_ref = normalize_rel_path(ref)
    if not normalized_ref:
        return ''
    normalized_ref = posixpath.normpath(normalized_ref)
    if normalized_ref == '.' or normalized_ref.startswith('../'):
        return ''
    return normalized_ref


def _validate_evidence_refs(
    refs: list[str],
    *,
    batch_dir: Path | None,
    allow_empty: bool,
    issues: list[str],
) -> None:
    if allow_empty and batch_dir is None and not refs:
        return
    seen = set()
    for ref in refs:
        token = _normalize_evidence_ref(ref)
        if not token:
            issues.append('field "evidence_refs" must contain batch-relative file paths.')
            continue
        if token in seen:
            issues.append(f'field "evidence_refs" must not contain duplicates: {token}')
            continue
        seen.add(token)
        if batch_dir is None:
            issues.append(
                'field "batch.path" must resolve before "evidence_refs" can be validated.'
            )
            continue
        candidate = batch_dir / token
        if not candidate.is_file():
            issues.append(f'field "evidence_refs" references missing file: {token}')


def _validate_integrity_flags(payload: dict[str, object], issues: list[str]) -> None:
    integrity = _require_mapping_field(payload, 'integrity', issues, label='integrity')
    if integrity is None:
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
            issues.append(f'integrity flag must be true: {key}')


def _validate_batch_fields(
    payload: dict[str, object],
    *,
    root: Path,
    issues: list[str],
    allow_empty: bool,
) -> None:
    batch = _require_mapping_field(payload, 'batch', issues, label='batch')
    if batch is None:
        return
    handoff_root = str(batch.get('handoff_root', '')).strip()
    if not handoff_root and not allow_empty:
        issues.append('field "batch.handoff_root" must be non-empty.')
    batch_path = str(batch.get('path', '')).strip()
    if not batch_path:
        if not allow_empty:
            issues.append('field "batch.path" must be non-empty.')
        return
    resolved = _resolve_batch_dir(payload, root=root)
    if resolved is None or not resolved.is_dir():
        issues.append('field "batch.path" must reference an existing batch directory.')


def _validate_required_files(
    payload: dict[str, object],
    issues: list[str],
    *,
    allow_empty: bool,
) -> None:
    records = payload.get('required_files')
    if not isinstance(records, list):
        issues.append('field "required_files" must be a non-empty array.')
        return
    if allow_empty and not records:
        return
    if not records:
        issues.append('field "required_files" must be a non-empty array.')
        return
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            issues.append(f'required_files[{index}] must be an object.')
            continue
        record_payload = mapping_or_empty(record)
        if record_payload.get('exists') is not True:
            path = record_payload.get('path', '<unknown>')
            issues.append(f'required file missing: {path}')


def _validate_manifest(
    payload: dict[str, object],
    issues: list[str],
    *,
    allow_empty: bool,
) -> None:
    manifest = _require_mapping_field(payload, 'manifest', issues, label='manifest')
    if manifest is None:
        return
    session_count = manifest.get('session_count')
    if (
        not isinstance(session_count, int)
        or session_count < 0
        or (session_count == 0 and not allow_empty)
    ):
        issues.append('field "manifest.session_count" must be a positive integer.')
    tier_counts = manifest.get('tier_counts')
    if not isinstance(tier_counts, MappingABC):
        issues.append('field "manifest.tier_counts" must be an object.')
        return
    tier_count_payload = mapping_or_empty(tier_counts)
    total = 0
    for key in ('A', 'B', 'C', 'unknown'):
        value = tier_count_payload.get(key)
        if not isinstance(value, int) or value < 0:
            issues.append(f'field "manifest.tier_counts.{key}" must be >= 0 integer.')
            continue
        total += value
    if isinstance(session_count, int) and total != session_count:
        issues.append(f'manifest tier total mismatch: tiers={total} session_count={session_count}')


def _validate_document_signals(payload: dict[str, object], issues: list[str]) -> None:
    documents = _require_mapping_field(payload, 'documents', issues, label='documents')
    if documents is None:
        return

    context = documents.get('context_synthesis')
    if not isinstance(context, MappingABC):
        issues.append('field "documents.context_synthesis" must be an object.')
    elif mapping_or_empty(context).get('all_sections_present') is not True:
        issues.append('context synthesis required sections are incomplete.')

    abstraction = documents.get('session_intent_abstraction')
    if not isinstance(abstraction, MappingABC):
        issues.append('field "documents.session_intent_abstraction" must be an object.')
    elif mapping_or_empty(abstraction).get('has_table_header') is not True:
        issues.append('session_intent_abstraction table header missing.')

    matrix = documents.get('session_intent_matrix')
    if not isinstance(matrix, MappingABC):
        issues.append('field "documents.session_intent_matrix" must be an object.')
    elif mapping_or_empty(matrix).get('has_table_header') is not True:
        issues.append('session_intent_matrix table header missing.')


def _validate_actionability(
    payload: dict[str, object],
    *,
    root: Path,
    issues: list[str],
    allow_empty: bool,
) -> None:
    evidence_refs = _expect_string_list(
        payload,
        'evidence_refs',
        issues,
        allow_empty=allow_empty,
    )
    _validate_evidence_refs(
        evidence_refs,
        batch_dir=_resolve_batch_dir(payload, root=root),
        allow_empty=allow_empty,
        issues=issues,
    )
    _expect_string_list(payload, 'next_steps', issues, allow_empty=False)


def _validate_latest_batch(
    payload: dict[str, object],
    *,
    root: Path,
    issues: list[str],
    allow_empty: bool,
) -> None:
    batch = _require_mapping_field(payload, 'batch', issues, label='batch')
    if batch is None:
        return
    batch_id = str(batch.get('id', '')).strip()
    handoff_root_raw = str(batch.get('handoff_root', '')).strip()
    handoff_root_rel = Path(handoff_root_raw) if handoff_root_raw else DEFAULT_HANDOFF_ROOT
    latest = _latest_batch_id(root=root, handoff_root_rel=handoff_root_rel)
    if not batch_id:
        if allow_empty and not latest:
            return
        issues.append('field "batch.id" must be non-empty.')
    elif latest and batch_id != latest:
        issues.append(f'batch id is not latest: contract={batch_id} latest={latest}')


def _collect_issues(payload: dict[str, object], *, root: Path) -> list[str]:
    issues: list[str] = []
    handoff_root_raw = ''
    batch = _mapping_field(payload, 'batch')
    if batch:
        handoff_root_raw = str(batch.get('handoff_root', '')).strip()
    handoff_root_rel = Path(handoff_root_raw) if handoff_root_raw else DEFAULT_HANDOFF_ROOT
    allow_empty = _latest_batch_id(root=root, handoff_root_rel=handoff_root_rel) == ''
    if payload.get('schema_version') != EXPECTED_SCHEMA_VERSION:
        issues.append(
            'schema_version mismatch: expected={} got={}'.format(
                EXPECTED_SCHEMA_VERSION,
                payload.get('schema_version'),
            )
        )
    generated_at = payload.get('generated_at_utc')
    if not isinstance(generated_at, str) or not generated_at.strip():
        issues.append('field "generated_at_utc" must be a non-empty string.')

    _validate_batch_fields(payload, root=root, issues=issues, allow_empty=allow_empty)
    _validate_required_files(payload, issues, allow_empty=allow_empty)
    _validate_manifest(payload, issues, allow_empty=allow_empty)
    _validate_document_signals(payload, issues)
    _validate_integrity_flags(payload, issues)
    _validate_actionability(payload, root=root, issues=issues, allow_empty=allow_empty)
    _validate_latest_batch(payload, root=root, issues=issues, allow_empty=allow_empty)
    return issues


def _run_contract_check() -> int:
    root = repo_root()
    contract_path = root / CONTRACT_PATH
    payload = _load_contract(contract_path)
    if payload is None:
        if _latest_batch_id(root=root, handoff_root_rel=DEFAULT_HANDOFF_ROOT) == '':
            return emit_issue_check_outcome(
                'Handoff Recovery Contract',
                rows=[
                    ('Path', CONTRACT_PATH.as_posix()),
                    ('State', 'empty handoff batch set'),
                ],
                issues=[],
                success_title='Handoff recovery contract',
            )
        return emit_issue_check_outcome(
            'Handoff Recovery Contract',
            rows=[('Path', CONTRACT_PATH.as_posix())],
            issues=['Contract JSON missing or invalid.'],
            hint='Run: di-effect repo governance report handoff-recovery',
            issue_title='Issue',
        )
    issues = _collect_issues(payload, root=root)
    batch = _mapping_field(payload, 'batch')
    batch_id = str(batch.get('id', '')).strip()
    rows = [('Path', CONTRACT_PATH.as_posix())]
    if batch_id:
        rows.append(('Batch', batch_id))
    return emit_issue_check_outcome(
        'Handoff Recovery Contract',
        rows=rows,
        issues=issues,
        success_title='Handoff recovery contract',
    )


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    command_name: str = build_command_plane_tool_text('control-plane.check.handoff-recovery'),
) -> int:
    """CLI entrypoint."""
    return run_no_arg_check_cli(
        'Handoff recovery contract',
        argv,
        usage=command_name,
        description='Validate handoff recovery contract artifact integrity.',
        run_check=_run_contract_check,
    )
