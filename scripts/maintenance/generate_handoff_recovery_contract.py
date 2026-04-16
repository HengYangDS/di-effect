#!/usr/bin/env python
"""Generate structured handoff recovery contract artifacts."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import load_json_document
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFF_RECOVERY_CONTRACT_JSON
from di_effect_tooling.repo.collaboration_artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_HANDOFF_ROOT = Path(SESSION_HANDOFF_REPORTS_ROOT)
DEFAULT_OUTPUT_JSON = Path(HANDOFF_RECOVERY_CONTRACT_JSON)
SCHEMA_VERSION = 2

REQUIRED_FILES = (
    'CONTEXT_SYNTHESIS.md',
    'SESSION_INTENT_ABSTRACTION.md',
    'SESSION_INTENT_MATRIX.md',
    'index.md',
    'manifest.json',
)

REQUIRED_CONTEXT_SECTIONS = (
    '## 2. Evidence Confidence',
    '### 2.1 Reconstruction Tiers',
    '## 10. Follow-up Plan (Actionable)',
)

REQUIRED_MATRIX_HEADER = '| # | Session | Chat ID | Status | Recoverability | User Msgs |'

REQUIRED_ABSTRACTION_HEADER = '| # | Session | Recoverability |'

_SESSION_ROW_TIER_RE = re.compile(r'^\|\s*\d+\s*\|[^\n]*\|\s*([ABC])-', re.MULTILINE)

_MANIFEST_TIER_FROM_STATUS = {
    'no_failure_seen_in_logs': 'A',
    'resume_failed_no_rollout': 'A',
}

_ALLOWED_STATUS = {
    'no_failure_seen_in_logs',
    'resume_failed_no_rollout',
    'error_seen_but_session_not_in_workspace',
}

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate handoff recovery contract JSON artifact.', add_completion=False)

HANDOFF_ROOT_OPTION = typer.Option(
    DEFAULT_HANDOFF_ROOT,
    '--handoff-root',
    help='Root directory containing handoff batches.',
)

BATCH_ID_OPTION = typer.Option(
    '',
    '--batch-id',
    help='Batch directory name override (defaults to latest under handoff root).',
)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT_JSON,
    '--output',
    help='Output contract JSON path.',
)


@app.command()
def run(
    ctx: typer.Context,
    handoff_root: Path = HANDOFF_ROOT_OPTION,
    batch_id: str = BATCH_ID_OPTION,
    output: Path = OUTPUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate handoff recovery contract JSON artifact."""
    args = prepare_cli_args(
        ctx,
        handoff_root=handoff_root,
        batch_id=batch_id,
        output=output,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Helpers
# ============================================================================


def _resolve_batch_dir(*, root: Path, handoff_root: Path, batch_id: str) -> Optional[Path]:
    """Resolve batch directory from explicit id or latest folder."""
    base_dir = handoff_root if handoff_root.is_absolute() else (root / handoff_root)
    if not base_dir.is_dir():
        return None
    batch_token = str(batch_id or '').strip()
    if batch_token:
        batch_dir = base_dir / batch_token
        return batch_dir if batch_dir.is_dir() else None
    candidates = sorted(path for path in base_dir.iterdir() if path.is_dir())
    if not candidates:
        return None
    return candidates[-1]


def _latest_batch_id(*, handoff_root: Path) -> str:
    """Return the latest batch directory name under the handoff root."""
    if not handoff_root.is_dir():
        return ''
    candidates = sorted(path.name for path in handoff_root.iterdir() if path.is_dir())
    return candidates[-1] if candidates else ''


def _path_under_root(*, root: Path, path: Path) -> str:
    """Return root-relative POSIX path when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _sha256(path: Path) -> str:
    """Return SHA256 hex digest for one file."""
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        while True:
            block = handle.read(8192)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _file_record(*, root: Path, path: Path) -> Dict[str, object]:
    """Build one file status record."""
    exists = path.is_file()
    record: Dict[str, object] = {
        'path': _path_under_root(root=root, path=path),
        'exists': exists,
        'size_bytes': int(path.stat().st_size) if exists else 0,
        'sha256': _sha256(path) if exists else '',
    }
    return record


def _load_manifest(path: Path) -> List[Dict[str, object]]:
    """Load manifest list with safe fallback."""
    if not path.is_file():
        return []
    try:
        payload = load_json_document(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    if not isinstance(payload, list):
        return []
    normalized: List[Dict[str, object]] = []
    for entry in payload:
        if isinstance(entry, dict):
            normalized.append(entry)
    return normalized


def _manifest_status_counts(entries: List[Dict[str, object]]) -> Dict[str, int]:
    """Return status counts from manifest entries."""
    counts: Dict[str, int] = {}
    for entry in entries:
        status = str(entry.get('status', '')).strip()
        if not status:
            status = 'unknown'
        counts[status] = counts.get(status, 0) + 1
    return dict(sorted(counts.items()))


def _manifest_invalid_entries(
    entries: List[Dict[str, object]],
    *,
    root: Path,
    handoff_root: Path,
) -> List[str]:
    """Collect manifest entry contract errors."""
    issues: List[str] = []
    for index, entry in enumerate(entries, start=1):
        status = str(entry.get('status', '')).strip()
        if status not in _ALLOWED_STATUS:
            issues.append('entry#{0}: invalid status {1!r}'.format(index, status))

        chat_id = str(entry.get('chat_id', '')).strip()
        if not chat_id:
            issues.append('entry#{0}: missing chat_id'.format(index))

        file_path_raw = str(entry.get('file', '')).strip()
        if not file_path_raw:
            issues.append('entry#{0}: missing file path'.format(index))
            continue
        file_path = Path(file_path_raw)
        if not file_path.is_absolute():
            file_path = root / file_path
        if not file_path.is_file():
            issues.append('entry#{0}: file missing {1}'.format(index, file_path_raw))
            continue
        try:
            file_path.relative_to(handoff_root)
        except ValueError:
            issues.append('entry#{0}: file not under handoff root {1}'.format(index, file_path_raw))
    return issues


def _tier_from_manifest_entry(entry: Dict[str, object]) -> str:
    """Infer recoverability tier from manifest entry status and message count."""
    status = str(entry.get('status', '')).strip()
    if status in _MANIFEST_TIER_FROM_STATUS:
        return _MANIFEST_TIER_FROM_STATUS[status]
    if status == 'error_seen_but_session_not_in_workspace':
        message_count_raw = entry.get('user_message_count', 0)
        message_count = int(message_count_raw) if isinstance(message_count_raw, (int, str)) else 0
        return 'B' if message_count > 0 else 'C'
    return 'unknown'


def _tier_counts_from_manifest(entries: List[Dict[str, object]]) -> Dict[str, int]:
    """Return tier counts inferred from manifest entries."""
    counts = {'A': 0, 'B': 0, 'C': 0, 'unknown': 0}
    for entry in entries:
        tier = _tier_from_manifest_entry(entry)
        counts[tier] = counts.get(tier, 0) + 1
    return counts


def _tier_counts_from_markdown(text: str) -> Dict[str, int]:
    """Return tier counts parsed from markdown table recoverability cells."""
    counts = {'A': 0, 'B': 0, 'C': 0}
    for tier in _SESSION_ROW_TIER_RE.findall(text):
        token = str(tier).strip().upper()
        if token in counts:
            counts[token] += 1
    return counts


def _all_sections_present(text: str, sections: List[str]) -> Dict[str, bool]:
    """Return section-presence map for one markdown text."""
    return {section: (section in text) for section in sections}


def _bool_all(values: Dict[str, bool]) -> bool:
    """Return True when all values are True."""
    return all(bool(flag) for flag in values.values())


def _collect_batch_evidence_refs(batch_dir: Path) -> List[str]:
    """Return deterministic batch-relative evidence file references."""
    refs: List[str] = []
    if not batch_dir.is_dir():
        return refs
    files = sorted(
        (path for path in batch_dir.rglob('*') if path.is_file()),
        key=lambda path: path.relative_to(batch_dir).as_posix(),
    )
    for path in files:
        if not path.is_file():
            continue
        refs.append(path.relative_to(batch_dir).as_posix())
    return refs


def _missing_required_file_names(required_file_records: List[Dict[str, object]]) -> List[str]:
    """Return missing required file names from file records."""
    names: List[str] = []
    for record in required_file_records:
        if bool(record.get('exists')):
            continue
        names.append(Path(str(record.get('path', ''))).name)
    return names


def _section_titles_missing(section_map: Dict[str, bool]) -> List[str]:
    """Return missing context section titles."""
    return [title for title, present in section_map.items() if not present]


def _build_next_steps(
    *,
    batch_dir: Path,
    handoff_root: Path,
    required_file_records: List[Dict[str, object]],
    manifest_issues: List[str],
    manifest_matches_sessions: bool,
    context_sections: Dict[str, bool],
    abstraction_header_ok: bool,
    matrix_header_ok: bool,
    tier_consistent: bool,
) -> List[str]:
    """Return deterministic handoff remediation guidance."""
    next_steps: List[str] = []
    missing_required = _missing_required_file_names(required_file_records)
    if missing_required:
        next_steps.append(
            'Restore missing handoff files and regenerate the contract: {0}.'.format(
                ', '.join(missing_required)
            )
        )
    if manifest_issues:
        next_steps.append(
            'Repair {0} invalid manifest entr{1} and rerun handoff generation.'.format(
                len(manifest_issues),
                'y' if len(manifest_issues) == 1 else 'ies',
            )
        )
    if not manifest_matches_sessions:
        next_steps.append('Reconcile manifest session count with files under sessions/.')
    missing_sections = _section_titles_missing(context_sections)
    if missing_sections:
        next_steps.append(
            'Complete required context synthesis sections: {0}.'.format(', '.join(missing_sections))
        )
    if not abstraction_header_ok:
        next_steps.append('Restore the required session intent abstraction table header.')
    if not matrix_header_ok:
        next_steps.append('Restore the required session intent matrix table header.')
    if not tier_consistent:
        next_steps.append(
            'Align recoverability tier counts across manifest, abstraction, and matrix.'
        )
    latest_batch = _latest_batch_id(handoff_root=handoff_root)
    if latest_batch and batch_dir.name != latest_batch:
        next_steps.append(
            'Regenerate the recovery contract for the latest handoff batch: {0}.'.format(
                latest_batch
            )
        )
    if not next_steps:
        next_steps.append(
            'Review evidence bundle and use the latest handoff batch for resume/recovery.'
        )
    return next_steps


def _batch_contract(
    *,
    root: Path,
    handoff_root: Path,
    batch_dir: Path,
) -> Dict[str, object]:
    """Build contract payload for one batch directory."""
    required_file_records = [
        _file_record(root=root, path=batch_dir / rel_path) for rel_path in REQUIRED_FILES
    ]
    required_files_ok = all(bool(record['exists']) for record in required_file_records)

    manifest_path = batch_dir / 'manifest.json'
    manifest_entries = _load_manifest(manifest_path)
    manifest_issues = _manifest_invalid_entries(
        manifest_entries,
        root=root,
        handoff_root=handoff_root,
    )
    status_counts = _manifest_status_counts(manifest_entries)
    manifest_tier_counts = _tier_counts_from_manifest(manifest_entries)

    sessions_dir = batch_dir / 'sessions'
    session_files = sorted(path for path in sessions_dir.glob('*.md') if path.is_file())
    session_count = len(session_files)
    manifest_count = len(manifest_entries)
    manifest_matches_sessions = manifest_count == session_count

    context_path = batch_dir / 'CONTEXT_SYNTHESIS.md'
    abstraction_path = batch_dir / 'SESSION_INTENT_ABSTRACTION.md'
    matrix_path = batch_dir / 'SESSION_INTENT_MATRIX.md'

    context_text = read_text(context_path, encoding='utf-8') if context_path.is_file() else ''
    abstraction_text = (
        read_text(abstraction_path, encoding='utf-8') if abstraction_path.is_file() else ''
    )
    matrix_text = read_text(matrix_path, encoding='utf-8') if matrix_path.is_file() else ''

    context_sections = _all_sections_present(context_text, list(REQUIRED_CONTEXT_SECTIONS))
    context_sections_ok = _bool_all(context_sections)

    abstraction_tier_counts = _tier_counts_from_markdown(abstraction_text)
    matrix_tier_counts = _tier_counts_from_markdown(matrix_text)
    abstraction_header_ok = REQUIRED_ABSTRACTION_HEADER in abstraction_text
    matrix_header_ok = REQUIRED_MATRIX_HEADER in matrix_text

    tier_consistent = (
        {key: manifest_tier_counts.get(key, 0) for key in ('A', 'B', 'C')}
        == abstraction_tier_counts
        == matrix_tier_counts
    )

    manifest_entries_resolve = len(manifest_issues) == 0
    status_values_valid = all(status in _ALLOWED_STATUS for status in status_counts)
    evidence_refs = _collect_batch_evidence_refs(batch_dir)

    return {
        'schema_version': SCHEMA_VERSION,
        'generated_at_utc': utc_now(),
        'batch': {
            'id': batch_dir.name,
            'handoff_root': _path_under_root(root=root, path=handoff_root),
            'path': _path_under_root(root=root, path=batch_dir),
        },
        'required_files': required_file_records,
        'manifest': {
            'path': _path_under_root(root=root, path=manifest_path),
            'session_count': manifest_count,
            'status_counts': status_counts,
            'tier_counts': manifest_tier_counts,
            'invalid_entries': manifest_issues,
            'all_entries_resolve': manifest_entries_resolve,
        },
        'sessions': {
            'directory': _path_under_root(root=root, path=sessions_dir),
            'file_count': session_count,
            'matches_manifest_count': manifest_matches_sessions,
        },
        'documents': {
            'context_synthesis': {
                'path': _path_under_root(root=root, path=context_path),
                'required_sections': context_sections,
                'all_sections_present': context_sections_ok,
            },
            'session_intent_abstraction': {
                'path': _path_under_root(root=root, path=abstraction_path),
                'has_table_header': abstraction_header_ok,
                'tier_counts': abstraction_tier_counts,
            },
            'session_intent_matrix': {
                'path': _path_under_root(root=root, path=matrix_path),
                'has_table_header': matrix_header_ok,
                'tier_counts': matrix_tier_counts,
            },
        },
        'integrity': {
            'all_required_files_present': required_files_ok,
            'status_values_valid': status_values_valid,
            'manifest_entries_resolve': manifest_entries_resolve,
            'manifest_matches_session_file_count': manifest_matches_sessions,
            'tier_counts_consistent': tier_consistent,
        },
        'evidence_refs': evidence_refs,
        'next_steps': _build_next_steps(
            batch_dir=batch_dir,
            handoff_root=handoff_root,
            required_file_records=required_file_records,
            manifest_issues=manifest_issues,
            manifest_matches_sessions=manifest_matches_sessions,
            context_sections=context_sections,
            abstraction_header_ok=abstraction_header_ok,
            matrix_header_ok=matrix_header_ok,
            tier_consistent=tier_consistent,
        ),
    }


def _empty_contract(*, root: Path, handoff_root: Path) -> Dict[str, object]:
    """Build a canonical empty-state contract when no handoff batches exist."""
    handoff_root_rel = _path_under_root(root=root, path=handoff_root)
    zero_tiers = {'A': 0, 'B': 0, 'C': 0}
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_at_utc': utc_now(),
        'batch': {
            'id': '',
            'handoff_root': handoff_root_rel,
            'path': '',
        },
        'required_files': [],
        'manifest': {
            'path': '',
            'session_count': 0,
            'status_counts': {},
            'tier_counts': {**zero_tiers, 'unknown': 0},
            'invalid_entries': [],
            'all_entries_resolve': True,
        },
        'sessions': {
            'directory': '',
            'file_count': 0,
            'matches_manifest_count': True,
        },
        'documents': {
            'context_synthesis': {
                'path': '',
                'required_sections': {},
                'all_sections_present': True,
            },
            'session_intent_abstraction': {
                'path': '',
                'has_table_header': True,
                'tier_counts': dict(zero_tiers),
            },
            'session_intent_matrix': {
                'path': '',
                'has_table_header': True,
                'tier_counts': dict(zero_tiers),
            },
        },
        'integrity': {
            'all_required_files_present': True,
            'status_values_valid': True,
            'manifest_entries_resolve': True,
            'manifest_matches_session_file_count': True,
            'tier_counts_consistent': True,
        },
        'evidence_refs': [],
        'next_steps': [
            'Generate a handoff batch under {0} before relying on the recovery contract.'.format(
                handoff_root_rel
            )
        ],
    }


def _run(args: SimpleNamespace) -> int:
    """Execute handoff recovery contract generation."""
    root = repo_root()
    handoff_root = (
        Path(args.handoff_root)
        if Path(args.handoff_root).is_absolute()
        else (root / Path(args.handoff_root))
    )
    batch_dir = _resolve_batch_dir(
        root=root,
        handoff_root=handoff_root,
        batch_id=str(args.batch_id or ''),
    )
    if batch_dir is None:
        payload = _empty_contract(root=root, handoff_root=handoff_root)
    else:
        payload = _batch_contract(root=root, handoff_root=handoff_root, batch_dir=batch_dir)
    output = Path(args.output)
    output_path = ensure_output_file(output if output.is_absolute() else (root / output))
    write_json_document(
        output_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        encoding='utf-8',
        newline='\n',
    )
    if batch_dir is None:
        emit_line(
            'No handoff batch found under {0}; wrote empty contract: {1}'.format(
                format_path(Path(args.handoff_root), SCRIPT_ROOT),
                format_path(output_path, SCRIPT_ROOT),
            )
        )
        return 0
    emit_line('Wrote handoff recovery contract: {0}'.format(format_path(output_path, SCRIPT_ROOT)))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return int(run_app(app))


if __name__ == '__main__':
    raise SystemExit(main())
