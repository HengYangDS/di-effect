#!/usr/bin/env python
"""Validate handoff recovery contract artifact integrity.

Exit codes:
  0: contract valid
  1: contract violations detected
"""

# ============================================================================
# Imports
# ============================================================================

import posixpath
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import cast

from di_effect_stdlib.config.env import get_env_bool
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFF_RECOVERY_CONTRACT_JSON
from di_effect_tooling.repo.collaboration_artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.policy_loader import normalize_rel_path
from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import generate_handoff_recovery_contract as generate_contract_module

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CONTRACT_PATH = Path(HANDOFF_RECOVERY_CONTRACT_JSON)
EXPECTED_SCHEMA_VERSION = 2
DEFAULT_HANDOFF_ROOT = Path(SESSION_HANDOFF_REPORTS_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _load_contract(path: Path) -> Optional[Dict[str, object]]:
    """Load contract payload from one JSON file."""
    if not path.is_file():
        return None
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None
    return cast(Optional[Dict[str, object]], payload)


def _is_var_artifact_path(path: Path, *, root: Path) -> bool:
    """Return whether a path resolves under the ignored var artifact root."""
    absolute = path if path.is_absolute() else (root / path)
    try:
        relative = absolute.relative_to(root)
    except ValueError:
        return False
    return bool(relative.parts) and relative.parts[0] == 'var'


def _should_heal_in_ci(path: Path, *, root: Path) -> bool:
    """Return whether CI should regenerate an ignored artifact before validating it."""
    return get_env_bool('CI', default=False) and _is_var_artifact_path(path, root=root)


def _generate_contract(root: Path) -> Optional[Dict[str, object]]:
    """Generate the contract artifact and reload it from disk."""
    result = generate_contract_module._run(  # noqa: SLF001
        SimpleNamespace(
            handoff_root=DEFAULT_HANDOFF_ROOT,
            batch_id='',
            output=CONTRACT_PATH,
        )
    )
    if result != 0:
        return None
    return _load_contract(root / CONTRACT_PATH)


def _resolve_batch_dir(payload: Dict[str, object], *, root: Path) -> Optional[Path]:
    """Return the resolved batch directory path when present."""
    batch = payload.get('batch')
    if not isinstance(batch, dict):
        return None
    path_raw = str(batch.get('path', '')).strip()
    if not path_raw:
        return None
    path = Path(path_raw)
    if not path.is_absolute():
        path = root / path
    return path


def _latest_batch_id(*, root: Path, handoff_root_rel: Path) -> str:
    """Return latest batch id from handoff root directories."""
    handoff_root = handoff_root_rel if handoff_root_rel.is_absolute() else (root / handoff_root_rel)
    if not handoff_root.is_dir():
        return ''
    batches = sorted(path.name for path in handoff_root.iterdir() if path.is_dir())
    return batches[-1] if batches else ''


def _expect_string_list(
    payload: Dict[str, object],
    key: str,
    issues: List[str],
    *,
    allow_empty: bool,
) -> List[str]:
    """Return one validated list of non-empty strings."""
    value = payload.get(key)
    if not isinstance(value, list):
        issues.append(f'field "{key}" must be an array of non-empty strings.')
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            issues.append(f'field "{key}" must be an array of non-empty strings.')
            return []
        items.append(item.strip())
    if not allow_empty and not items:
        issues.append(f'field "{key}" must not be empty.')
    return items


def _normalize_evidence_ref(ref: str) -> str:
    """Return one normalized batch-relative evidence reference."""
    token = cast(str, normalize_rel_path(ref))
    if not token:
        return ''
    token = posixpath.normpath(token)
    if token == '.' or token.startswith('../'):
        return ''
    return token


def _validate_evidence_refs(
    refs: List[str],
    *,
    batch_dir: Optional[Path],
    allow_empty: bool,
    issues: List[str],
) -> None:
    """Validate batch-relative evidence file references."""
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


def _validate_batch_fields(
    payload: Dict[str, object],
    *,
    root: Path,
    issues: List[str],
    allow_empty: bool,
) -> None:
    """Validate batch metadata and path existence."""
    batch = payload.get('batch')
    if not isinstance(batch, dict):
        issues.append('field "batch" must be an object.')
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
    payload: Dict[str, object],
    issues: List[str],
    *,
    allow_empty: bool,
) -> None:
    """Validate required file records."""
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
            issues.append('required_files[{0}] must be an object.'.format(index))
            continue
        if record.get('exists') is not True:
            path = record.get('path', '<unknown>')
            issues.append('required file missing: {0}'.format(path))


def _validate_manifest(
    payload: Dict[str, object],
    issues: List[str],
    *,
    allow_empty: bool,
) -> None:
    """Validate manifest section counts and tier totals."""
    manifest = payload.get('manifest')
    if not isinstance(manifest, dict):
        issues.append('field "manifest" must be an object.')
        return
    session_count = manifest.get('session_count')
    if (
        not isinstance(session_count, int)
        or session_count < 0
        or (session_count == 0 and not allow_empty)
    ):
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


def _validate_actionability(
    payload: Dict[str, object],
    *,
    root: Path,
    issues: List[str],
    allow_empty: bool,
) -> None:
    """Validate evidence references and next-step guidance."""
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
    payload: Dict[str, object],
    *,
    root: Path,
    issues: List[str],
    allow_empty: bool,
) -> None:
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
        if allow_empty and not latest:
            return
        issues.append('field "batch.id" must be non-empty.')
    elif latest and batch_id != latest:
        issues.append('batch id is not latest: contract={0} latest={1}'.format(batch_id, latest))


def _collect_issues(payload: Dict[str, object], *, root: Path) -> List[str]:
    """Collect contract validation issues."""
    issues: List[str] = []
    batch = payload.get('batch')
    handoff_root_raw = ''
    if isinstance(batch, dict):
        handoff_root_raw = str(batch.get('handoff_root', '')).strip()
    handoff_root_rel = Path(handoff_root_raw) if handoff_root_raw else DEFAULT_HANDOFF_ROOT
    allow_empty = _latest_batch_id(root=root, handoff_root_rel=handoff_root_rel) == ''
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

    _validate_batch_fields(payload, root=root, issues=issues, allow_empty=allow_empty)
    _validate_required_files(payload, issues, allow_empty=allow_empty)
    _validate_manifest(payload, issues, allow_empty=allow_empty)
    _validate_document_signals(payload, issues)
    _validate_integrity_flags(payload, issues)
    _validate_actionability(payload, root=root, issues=issues, allow_empty=allow_empty)
    _validate_latest_batch(payload, root=root, issues=issues, allow_empty=allow_empty)
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    contract_path = root / CONTRACT_PATH
    payload = _load_contract(contract_path)
    if payload is None and _should_heal_in_ci(CONTRACT_PATH, root=root):
        payload = _generate_contract(root)
    if payload is None:
        emit_check_failure_report(
            'Handoff Recovery Contract',
            rows=[('Path', CONTRACT_PATH.as_posix())],
            issues=['Contract JSON missing or invalid.'],
            hint='Run: python -m scripts.maintenance.generate_handoff_recovery_contract',
            issue_title='Issue',
        )
        return 1
    issues = _collect_issues(payload, root=root)
    if issues and _should_heal_in_ci(CONTRACT_PATH, root=root):
        payload = _generate_contract(root)
        if payload is not None:
            issues = _collect_issues(payload, root=root)
    if issues:
        assert payload is not None
        batch = payload.get('batch')
        batch_id = str(batch.get('id', '')).strip() if isinstance(batch, dict) else ''
        rows = [('Path', CONTRACT_PATH.as_posix())]
        if batch_id:
            rows.append(('Batch', batch_id))
        emit_check_failure_report(
            'Handoff Recovery Contract',
            rows=rows,
            issues=issues,
        )
        return 1
    emit_check_success('Handoff recovery contract')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
