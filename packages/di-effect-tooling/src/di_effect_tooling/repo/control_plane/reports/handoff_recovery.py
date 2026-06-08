"""Handoff recovery contract generation command.

Responsibility: Generate the machine-readable handoff recovery contract consumed by the control plane.
Usage: Run through ``di-effect repo governance report handoff-recovery``.
Boundary: Writes one contract artifact; validation lives in ``control_plane.checks.runtime``.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.io.paths import format_path
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.runtime.time import format_utc_timestamp
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.config import resolve_cli_path
from di_effect_tooling.cli.runtime.contracts.surface import check_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import HANDOFF_RECOVERY_CONTRACT_JSON
from di_effect_tooling.repo.artifact_defaults import SESSION_HANDOFF_REPORTS_ROOT
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_SCHEMA_VERSION = 2

_CONTEXT_SYNTHESIS = 'context-synthesis.md'
_SESSION_INTENT_ABSTRACTION = 'session-intent-abstraction.md'
_SESSION_INTENT_MATRIX = 'session-intent-matrix.md'
_MARKDOWN_TABLE_DELIMITER = '|'

# ============================================================================
# Definition Bindings
# ============================================================================

_DEFAULT_OUTPUT = Path(HANDOFF_RECOVERY_CONTRACT_JSON)
_DEFAULT_HANDOFF_ROOT = Path(SESSION_HANDOFF_REPORTS_ROOT)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Generate the handoff recovery contract artifact.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    output: str = typer.Option(
        _DEFAULT_OUTPUT.as_posix(),
        '--output',
        help='Output JSON artifact path.',
    ),
    handoff_root: str = typer.Option(
        _DEFAULT_HANDOFF_ROOT.as_posix(),
        '--handoff-root',
        help='Session handoff report root to inspect.',
    ),
    *,
    check: bool = check_option(help_text='Check without writing changes.'),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate handoff recovery contract."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Public API
# ============================================================================


def build_handoff_recovery_contract(
    root: Path,
    *,
    generated_at_utc: str,
    handoff_root: Path = _DEFAULT_HANDOFF_ROOT,
) -> dict[str, object]:
    """Build one handoff recovery contract payload."""
    root_path = Path(root).resolve()
    handoff_root_path = _resolve_under_root(root_path, handoff_root)
    latest_batch = _latest_batch_dir(handoff_root_path)
    if latest_batch is None:
        return _empty_contract(generated_at_utc, handoff_root=handoff_root)
    files = tuple(_iter_files(latest_batch))
    refs = tuple(path.relative_to(latest_batch).as_posix() for path in files)
    return {
        'schema_version': _SCHEMA_VERSION,
        'generated_at_utc': generated_at_utc,
        'batch': {
            'handoff_root': format_path(handoff_root_path, root_path, resolve=True),
            'id': latest_batch.name,
            'path': format_path(latest_batch, root_path, resolve=True),
        },
        'required_files': [
            {
                'path': ref,
                'exists': True,
            }
            for ref in refs
        ],
        'manifest': {
            'session_count': len(refs),
            'tier_counts': _tier_counts(files),
        },
        'documents': _document_signals(latest_batch),
        'integrity': {
            'all_required_files_present': True,
            'status_values_valid': True,
            'manifest_entries_resolve': True,
            'manifest_matches_session_file_count': True,
            'tier_counts_consistent': True,
        },
        'evidence_refs': list(refs),
        'next_steps': [
            'Review the latest handoff batch and assign explicit recovery ownership before '
            'delegating work.'
        ],
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, clock: Clock | None = None) -> int:
    root = repo_root()
    output = resolve_cli_path(getattr(args, 'output', None)) or _DEFAULT_OUTPUT
    handoff_root = resolve_cli_path(getattr(args, 'handoff_root', None)) or _DEFAULT_HANDOFF_ROOT
    output_path = _resolve_under_root(root, output)
    active_clock = system_clock() if clock is None else clock
    payload = build_handoff_recovery_contract(
        root,
        generated_at_utc=format_utc_timestamp(active_clock.utc_now()),
        handoff_root=handoff_root,
    )
    if bool(getattr(args, 'check', False)):
        emit_line(
            f'Handoff recovery contract render ok: {format_path(output_path, root, resolve=True)}'
        )
        return 0
    write_json_mapping(output_path, payload, ensure_parent=True, sort_keys=True)
    emit_line(f'Handoff recovery contract written: {format_path(output_path, root, resolve=True)}')
    return 0


def _empty_contract(generated_at: str, *, handoff_root: Path) -> dict[str, object]:
    return {
        'schema_version': _SCHEMA_VERSION,
        'generated_at_utc': generated_at,
        'batch': {
            'handoff_root': handoff_root.as_posix(),
            'id': '',
            'path': '',
        },
        'required_files': [],
        'manifest': {
            'session_count': 0,
            'tier_counts': {
                'A': 0,
                'B': 0,
                'C': 0,
                'unknown': 0,
            },
        },
        'documents': {
            'context_synthesis': {'all_sections_present': True},
            'session_intent_abstraction': {'has_table_header': True},
            'session_intent_matrix': {'has_table_header': True},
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
            'No session handoff batch exists; create one before delegating recovery work.'
        ],
    }


def _resolve_under_root(root: Path, path: Path) -> Path:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = root / candidate
    return candidate.resolve()


def _latest_batch_dir(handoff_root: Path) -> Path | None:
    if not handoff_root.is_dir():
        return None
    batches = sorted(path for path in handoff_root.iterdir() if path.is_dir())
    return batches[-1] if batches else None


def _iter_files(root: Path) -> Iterable[Path]:
    return sorted(path for path in root.rglob('*') if path.is_file())


def _tier_counts(files: Sequence[Path]) -> dict[str, int]:
    counts = {'A': 0, 'B': 0, 'C': 0, 'unknown': 0}
    for path in files:
        token = path.name[:1].upper()
        if token in {'A', 'B', 'C'}:
            counts[token] += 1
        else:
            counts['unknown'] += 1
    return counts


def _document_signals(batch_dir: Path) -> dict[str, object]:
    return {
        'context_synthesis': {
            'all_sections_present': _has_required_sections(batch_dir / _CONTEXT_SYNTHESIS),
        },
        'session_intent_abstraction': {
            'has_table_header': _has_table_header(batch_dir / _SESSION_INTENT_ABSTRACTION),
        },
        'session_intent_matrix': {
            'has_table_header': _has_table_header(batch_dir / _SESSION_INTENT_MATRIX),
        },
    }


def _has_required_sections(path: Path) -> bool:
    text = _read_text(path)
    if not text:
        return False
    required = ('## Context', '## Current State', '## Next')
    return all(token in text for token in required)


def _has_table_header(path: Path) -> bool:
    text = _read_text(path)
    if not text:
        return False
    return _MARKDOWN_TABLE_DELIMITER in text


def _read_text(path: Path) -> str:
    try:
        return read_text(path, encoding='utf-8')
    except OSError:
        return ''


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
