"""Add missing Last Updated metadata to SSOT documents.

Responsibility: backfill one Last Updated field from git history when SSOT docs lack it.
Usage: run `di-effect docs add-dates`.
Boundary: repository-local doc reads/writes plus shared git-history lookup; no network access.
"""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import Optional
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.docs.docos.runtime.clock import utc_today_iso
from di_effect_tooling.docs.docos.runtime.history import resolve_git_last_modified_date
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option

# ============================================================================
# Types and Constants
# ============================================================================

REPO_ROOT = repo_root()

# ============================================================================
# CLI
# ============================================================================

CHECK_OPTION = check_option(help_text='Check only, do not modify files.')

FILE_OPTION = typer.Option(None, '--file', help='Process specific file instead of all SSOT docs.')

INCLUDE_ARCHIVE_OPTION = typer.Option(
    False, '--include-archive', help='Include docs/.archive in the scan.'
)

VERBOSE_OPTION = typer.Option(False, '--verbose', '-v', help='Verbose output.')

app = typer.Typer(help='Add missing date fields to SSOT docs.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = CHECK_OPTION,
    file: Optional[Path] = FILE_OPTION,
    include_archive: bool = INCLUDE_ARCHIVE_OPTION,
    verbose: bool = VERBOSE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Main entry point."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    # Determine which files to process.
    docs_dir = REPO_ROOT / 'docs' / 'ssot'
    files = (
        [args.file]
        if args.file
        else _iter_doc_files(docs_dir, include_archive=args.include_archive)
    )

    emit_line(f'{"Checking" if args.check else "Processing"} {len(files)} files...\\n')

    modified_files = []

    for filepath in files:
        if _process_file(filepath, check_only=args.check):
            modified_files.append(filepath)

            if args.verbose:
                action = 'Would add' if args.check else 'Added'
                try:
                    display_path = filepath.relative_to(docs_dir)
                except ValueError:
                    display_path = filepath
                emit_line(f'{action} date field: {display_path}')

    if modified_files:
        status = 'would be updated' if args.check else 'updated'
        emit_line(f'\\n{len(modified_files)} files {status}.')
        return 1 if args.check else 0

    emit_line('\\nNo files required updates.')
    return 0


def _matches_metadata_label(line: str, *labels: str) -> bool:
    return any(
        re.match(_METADATA_LABEL_TEMPLATE.format(label=re.escape(label)), line) for label in labels
    )


def _resolve_last_modified_iso(filepath: Path) -> str:
    try:
        query_path = filepath.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        query_path = filepath.as_posix()
    last_modified = resolve_git_last_modified_date(query_path, REPO_ROOT)
    return utc_today_iso() if last_modified is None else last_modified.isoformat()


def _has_date_field(content: str) -> bool:
    return any(_matches_metadata_label(line, *_DATE_FIELD_LABELS) for line in content.splitlines())


def _add_date_field(content: str, date: str) -> str:
    lines = content.split('\n')
    new_lines = []
    date_added = False

    for i, line in enumerate(lines):
        new_lines.append(line)

        # Look for Status field
        if (
            not date_added
            and _matches_metadata_label(line, 'Status')
            and i + 1 < len(lines)
            and not _matches_metadata_label(lines[i + 1], *_DATE_FIELD_LABELS)
        ):
            # Add date field after status
            new_lines.append(f'- **Last Updated**: {date}')
            date_added = True

    return '\n'.join(new_lines)


def _process_file(filepath: Path, check_only: bool = False) -> bool:
    try:
        content = read_text(filepath, encoding='utf-8')

        if _has_date_field(content):
            return False

        # Get last modification date from git
        date = _resolve_last_modified_iso(filepath)

        # Add date field
        new_content = _add_date_field(content, date)

        if new_content == content:
            # Could not add date (no Status field or other issue)
            return False

        if not check_only:
            write_text_path(filepath, new_content, encoding='utf-8', newline='\n')

        return True

    except Exception as e:  # noqa: BLE001
        emit_line(f'Error processing {filepath}: {e}', file=sys.stderr)
        return False


def _iter_doc_files(docs_root: Path, *, include_archive: bool) -> list:
    candidates = resolve_doc_paths(docs_root, repo_root=REPO_ROOT)
    if include_archive:
        return candidates
    return [path for path in candidates if '.archive' not in path.parts]


# ============================================================================
# Module State
# ============================================================================

_METADATA_LABEL_TEMPLATE = r'^-\s+\*\*{label}(?:\*\*:|:\*\*)'
_DATE_FIELD_LABELS = ('Date', 'Last Updated', 'Updated')

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
