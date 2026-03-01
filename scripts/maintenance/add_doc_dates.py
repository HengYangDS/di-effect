"""Add 'Last Updated' field to documents missing it.

Uses git history to determine last modification date for each file.

Usage:
    python scripts/maintenance/add_doc_dates.py [--check] [--file FILE] [--include-archive]
"""

# ============================================================================
# Imports
# ============================================================================

import datetime
import pathlib
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._doc_utils import resolve_doc_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._tooling import run_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
REPO_ROOT = repo_root()

# ============================================================================
# CLI
# ============================================================================

CHECK_OPTION = typer.Option(False, '--check', help='Check only, do not modify files.')

FILE_OPTION = typer.Option(None, '--file', help='Process specific file instead of all SSOT docs.')

INCLUDE_ARCHIVE_OPTION = typer.Option(
    False, '--include-archive', help='Include docs/ssot/.archive in the scan.'
)

VERBOSE_OPTION = typer.Option(False, '--verbose', '-v', help='Verbose output.')

app = typer.Typer(help='Add missing date fields to SSOT docs.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    check: bool = CHECK_OPTION,
    file: Optional[pathlib.Path] = FILE_OPTION,
    include_archive: bool = INCLUDE_ARCHIVE_OPTION,
    verbose: bool = VERBOSE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Main entry point."""
    args = SimpleNamespace(
        check=check,
        file=file,
        include_archive=include_archive,
        verbose=verbose,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    # Determine which files to process.
    docs_dir = REPO_ROOT / 'docs' / 'ssot'
    files = [file] if file else _iter_doc_files(docs_dir, include_archive=include_archive)

    emit_line(f'{"Checking" if check else "Processing"} {len(files)} files...\\n')

    modified_files = []

    for filepath in files:
        if _process_file(filepath, check_only=check):
            modified_files.append(filepath)

            if verbose:
                action = 'Would add' if check else 'Added'
                try:
                    display_path = filepath.relative_to(docs_dir)
                except ValueError:
                    display_path = filepath
                emit_line(f'{action} date field: {display_path}')

    if modified_files:
        status = 'would be updated' if check else 'updated'
        emit_line(f'\\n{len(modified_files)} files {status}.')
        return 1 if check else 0

    emit_line('\\nNo files required updates.')
    return 0


# ============================================================================
# Helpers
# ============================================================================

DATE_FIELD_PATTERNS = (
    re.compile(r'^-\s+\*\*Date:\*\*', re.MULTILINE),
    re.compile(r'^-\s+\*\*Last Updated:\*\*', re.MULTILINE),
    re.compile(r'^-\s+\*\*Updated:\*\*', re.MULTILINE),
)


def _today_iso() -> str:
    """Return today's date as an ISO string (UTC)."""
    return datetime.datetime.now(tz=datetime.timezone.utc).date().isoformat()


def _get_git_last_modified(filepath: pathlib.Path) -> str:
    """Get last modification date from git history.

    Returns:
        Date string in YYYY-MM-DD format, or today's date if not in git
    """
    try:
        result = run_command(
            ['git', 'log', '-1', '--format=%ci', '--', str(filepath)],
            check=True,
            cwd=REPO_ROOT,
            capture_output=True,
        )

        if result.stdout.strip():
            # Parse git date (format: 2026-02-20 12:34:56 +0800)
            return result.stdout.strip().split()[0]
        # File not in git yet, use today
        return _today_iso()

    except (subprocess.CalledProcessError, FileNotFoundError):
        # Git not available or other error, use today
        return _today_iso()


def _has_date_field(content: str) -> bool:
    """Check if document has a date field."""
    return any(pattern.search(content) for pattern in DATE_FIELD_PATTERNS)


def _add_date_field(content: str, date: str) -> str:
    """Add 'Last Updated' field after Status field if present.

    Args:
        content: Original file content
        date: Date string in YYYY-MM-DD format

    Returns:
        Modified content with date field added
    """
    lines = content.split('\n')
    new_lines = []
    date_added = False

    for i, line in enumerate(lines):
        new_lines.append(line)

        # Look for Status field
        if (
            not date_added
            and re.match(r'^-\s+\*\*Status:\*\*', line)
            and i + 1 < len(lines)
            and not re.match(r'^-\s+\*\*(?:Date|Last Updated|Updated):\*\*', lines[i + 1])
        ):
            # Add date field after status
            new_lines.append(f'- **Last Updated**: {date}')
            date_added = True

    return '\n'.join(new_lines)


def _process_file(filepath: pathlib.Path, check_only: bool = False) -> bool:
    """Process a single file.

    Args:
        filepath: Path to markdown file
        check_only: If True, only check without modifying

    Returns:
        True if file was modified (or would be in check mode), False otherwise
    """
    try:
        content = read_text(filepath, encoding='utf-8')

        if _has_date_field(content):
            return False

        # Get last modification date from git
        date = _get_git_last_modified(filepath)

        # Add date field
        new_content = _add_date_field(content, date)

        if new_content == content:
            # Could not add date (no Status field or other issue)
            return False

        if not check_only:
            write_text(filepath, new_content, encoding='utf-8', newline='\n')

        return True

    except Exception as e:
        emit_line(f'Error processing {filepath}: {e}', file=sys.stderr)
        return False


def _iter_doc_files(docs_root: Path, *, include_archive: bool) -> list:
    candidates = resolve_doc_paths(docs_root, repo_root=REPO_ROOT)
    if include_archive:
        return candidates
    return [path for path in candidates if '.archive' not in path.parts]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
