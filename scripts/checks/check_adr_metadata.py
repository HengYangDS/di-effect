"""Validate ADR metadata against the Version History table."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.paths import resolve_doc_paths
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


LATEST_RE = re.compile(r'^- \*\*Latest Version\*\*:\s*(\d+\.\d+)\s*$')
UPDATED_RE = re.compile(r'^- \*\*Updated\*\*:\s*(\d{4}-\d{2}-\d{2})\s*$')
HISTORY_HEADING_RE = re.compile(r'^#{1,6}\s+Version History\b', re.IGNORECASE)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate ADR metadata against the Version History table.',
    add_completion=False,
)

_PATHS_ARG = typer.Argument(
    None,
    help='ADR files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the ADR metadata validation."""
    args = SimpleNamespace(paths=paths)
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


def _find_metadata(lines: List[str]) -> Tuple[Optional[str], Optional[str]]:
    """Find Latest Version and Updated metadata values."""
    latest = None
    updated = None
    for line in lines:
        if latest is None:
            match = LATEST_RE.match(line)
            if match:
                latest = match.group(1)
                continue
        if updated is None:
            match = UPDATED_RE.match(line)
            if match:
                updated = match.group(1)
        if latest and updated:
            break
    return latest, updated


def _parse_table_header(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
    """Parse a markdown table header starting at the given index."""
    idx = start_idx
    while idx < len(lines):
        if lines[idx].strip().startswith('|'):
            break
        if lines[idx].strip().startswith('## '):
            return [], idx
        idx += 1

    if idx >= len(lines) or not lines[idx].strip().startswith('|'):
        return [], idx

    header_cols = [col.strip() for col in lines[idx].strip().strip('|').split('|')]
    idx += 1
    if idx < len(lines) and re.match(r'^\|\s*-', lines[idx].strip()):
        idx += 1

    return header_cols, idx


def _find_version_history(lines: List[str]) -> Tuple[Optional[str], Optional[str]]:
    """Find the latest version/date from the Version History table."""
    idx = 0
    while idx < len(lines):
        if HISTORY_HEADING_RE.match(lines[idx]):
            header_cols, row_idx = _parse_table_header(lines, idx + 1)
            if not header_cols:
                return None, None

            version_idx, date_idx = _version_history_indices(header_cols)
            if version_idx is None or date_idx is None:
                return None, None
            return _find_version_row(lines, row_idx, version_idx, date_idx)
        idx += 1
    return None, None


def _find_split_version_history(path: Path) -> Tuple[Optional[str], Optional[str]]:
    """Find Version History data from split history files."""
    candidates = sorted(path.parent.glob('*_VERSION_HISTORY.md'))
    for candidate in candidates:
        lines = read_text(candidate, encoding='utf-8-sig').splitlines()
        version, date = _find_version_history(lines)
        if version and date:
            return version, date
    return None, None


def _version_history_indices(
    header_cols: List[str],
) -> Tuple[Optional[int], Optional[int]]:
    """Return version history indices."""
    version_idx = None
    date_idx = None
    for col_idx, col in enumerate(header_cols):
        lowered = col.lower()
        if lowered == 'version':
            version_idx = col_idx
        elif lowered == 'date':
            date_idx = col_idx
    return version_idx, date_idx


def _find_version_row(
    lines: List[str],
    row_idx: int,
    version_idx: int,
    date_idx: int,
) -> Tuple[Optional[str], Optional[str]]:
    """Find version row."""
    while row_idx < len(lines):
        row = lines[row_idx].strip()
        if not row.startswith('|'):
            break
        cols = [col.strip() for col in row.strip('|').split('|')]
        if len(cols) > max(version_idx, date_idx):
            return cols[version_idx], cols[date_idx]
        row_idx += 1
    return None, None


def _collect_adr_files(root: Path, adr_root: Path, raw_paths: List[Path]) -> List[Path]:
    """Collect ADR markdown files under the ADR root."""
    candidates = resolve_doc_paths(
        adr_root,
        paths=raw_paths or [adr_root],
        repo_root=root,
    )
    adr_files: List[Path] = []
    for path in candidates:
        try:
            path.relative_to(adr_root)
        except ValueError:
            continue
        if not path.name.startswith('ADR-') or path.suffix.lower() != '.md':
            continue
        adr_files.append(path)
    return adr_files


def _validate_adr_file(path: Path) -> List[str]:
    """Validate a single ADR file's metadata."""
    errors: List[str] = []
    lines = read_text(path, encoding='utf-8-sig').splitlines()
    latest, updated = _find_metadata(lines)
    top_version, top_date = _find_version_history(lines)
    if top_version is None or top_date is None:
        top_version, top_date = _find_split_version_history(path)

    if latest is None:
        errors.append(f'{path}: missing Latest Version metadata')
    if updated is None:
        errors.append(f'{path}: missing Updated metadata')
    if top_version is None or top_date is None:
        errors.append(f'{path}: missing Version History table data')
        return errors
    if latest is not None and latest != top_version:
        errors.append(
            f'{path}: Latest Version {latest} does not match Version History {top_version}'
        )
    if updated is not None and updated != top_date:
        errors.append(f'{path}: Updated {updated} does not match Version History date {top_date}')
    return errors


def _validate_adr_files(paths: List[Path]) -> List[str]:
    """Validate all ADR files and return errors."""
    errors: List[str] = []
    for path in sorted(paths):
        errors.extend(_validate_adr_file(path))
    return errors


def _run(args) -> int:
    """Execute the ADR metadata check."""
    root = repo_root()
    adr_root = root / 'docs' / 'ssot' / 'adr'

    adr_files = _collect_adr_files(root, adr_root, args.paths)
    if not adr_files:
        emit_check_skip('ADR metadata', reason='no ADR files to check')
        return 0

    errors = _validate_adr_files(adr_files)
    if errors:
        emit_check_failure_report(
            'ADR metadata',
            issues=errors,
            hint='keep Latest Version and Updated metadata aligned with Version History table data',
        )
        return 1

    emit_check_success('ADR metadata')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
