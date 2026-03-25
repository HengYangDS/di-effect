#!/usr/bin/env python
"""Generate structured handoff recovery contract artifacts."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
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
SCHEMA_VERSION = 1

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
    args = SimpleNamespace(
        handoff_root=handoff_root,
        batch_id=batch_id,
        output=output,
    )
    apply_cli_options(
        ctx,
        args,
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
        payload = json.loads(read_text(path, encoding='utf-8'))
    except json.JSONDecodeError:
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
        message_count = int(entry.get('user_message_count', 0) or 0)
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

    tier_consistent = (
        {key: manifest_tier_counts.get(key, 0) for key in ('A', 'B', 'C')}
        == abstraction_tier_counts
        == matrix_tier_counts
    )

    manifest_entries_resolve = len(manifest_issues) == 0
    status_values_valid = all(status in _ALLOWED_STATUS for status in status_counts)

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
                'has_table_header': REQUIRED_ABSTRACTION_HEADER in abstraction_text,
                'tier_counts': abstraction_tier_counts,
            },
            'session_intent_matrix': {
                'path': _path_under_root(root=root, path=matrix_path),
                'has_table_header': REQUIRED_MATRIX_HEADER in matrix_text,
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
    }


def _empty_contract(*, root: Path, handoff_root: Path) -> Dict[str, object]:
    """Build a zero-session contract when no handoff batch exists."""
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_at_utc': utc_now(),
        'batch': {
            'id': '',
            'handoff_root': _path_under_root(root=root, path=handoff_root),
            'path': '',
        },
        'required_files': [],
        'manifest': {
            'path': '',
            'session_count': 0,
            'status_counts': {},
            'tier_counts': {'A': 0, 'B': 0, 'C': 0, 'unknown': 0},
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
                'tier_counts': {'A': 0, 'B': 0, 'C': 0},
            },
            'session_intent_matrix': {
                'path': '',
                'has_table_header': True,
                'tier_counts': {'A': 0, 'B': 0, 'C': 0},
            },
        },
        'integrity': {
            'all_required_files_present': True,
            'status_values_valid': True,
            'manifest_entries_resolve': True,
            'manifest_matches_session_file_count': True,
            'tier_counts_consistent': True,
        },
    }


def _write_contract(*, output: Path, payload: Dict[str, object]) -> Path:
    """Write one contract payload to disk and return the output path."""
    output_path = ensure_output_file(output)
    write_text(
        output_path,
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
        encoding='utf-8',
        newline='\n',
    )
    return output_path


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
        output_path = _write_contract(
            output=Path(args.output),
            payload=_empty_contract(root=root, handoff_root=handoff_root),
        )
        emit_line(
            'No handoff batch found under {0}; wrote empty handoff recovery contract: {1}'.format(
                format_path(Path(args.handoff_root), SCRIPT_ROOT),
                format_path(output_path, SCRIPT_ROOT),
            )
        )
        return 0

    payload = _batch_contract(root=root, handoff_root=handoff_root, batch_dir=batch_dir)
    output_path = _write_contract(output=Path(args.output), payload=payload)
    emit_line('Wrote handoff recovery contract: {0}'.format(format_path(output_path, SCRIPT_ROOT)))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
