"""Check SSOT docs for version history sections."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.text.paths import iter_text_paths
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))


ROOT = Path('docs/ssot')

HISTORY_HEADING_RE = re.compile(
    r'^#{2,}\s+(?:\d+(?:\.\d+)?\.?\s+)?(version history|change log|changelog)\b',
    re.IGNORECASE,
)
UPDATES_HEADING_RE = re.compile(r'^#{2,}\s+recent updates\b', re.IGNORECASE)
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
VERSION_RE = re.compile(r'^\d+\.\d+$')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check SSOT docs for version history sections.', add_completion=False)

_PATHS_ARG = typer.Argument(
    None,
    help='Markdown files or directories to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = _PATHS_ARG,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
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


def _is_code_fence(line: str) -> bool:
    return line.strip().startswith('```')


def _find_table_header(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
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


def _find_column(header_cols: List[str], name: str) -> Optional[int]:
    """Find column."""
    target = name.lower()
    for col_idx, col in enumerate(header_cols):
        if col.lower() == target:
            return col_idx
    return None


def _collect_table_rows(lines: List[str], start_idx: int) -> Tuple[List[List[str]], int]:
    """Return collect table rows."""
    rows: List[List[str]] = []
    idx = start_idx
    while idx < len(lines):
        row = lines[idx].strip()
        if not row.startswith('|'):
            break
        cols = [col.strip() for col in row.strip('|').split('|')]
        rows.append(cols)
        idx += 1
    return rows, idx


def _parse_table(lines: List[str], start_idx: int) -> Tuple[List[str], List[List[str]], int]:
    """Parse table."""
    header_cols, row_idx = _find_table_header(lines, start_idx)
    if not header_cols:
        return [], [], row_idx
    rows, next_idx = _collect_table_rows(lines, row_idx)
    return header_cols, rows, next_idx


def _check_date_order(dates: List[datetime], path: Path, heading: str, errors: List[str]) -> None:
    """Return check date order."""
    for current, next_dt in zip(dates, dates[1:]):
        if current < next_dt:
            errors.append(f'{path}: {heading} not in reverse chronological order')
            break


def _validate_history_table(
    path: Path,
    heading: str,
    header_cols: List[str],
    rows: List[List[str]],
) -> List[str]:
    """Validate history table."""
    errors: List[str] = []
    version_idx = _find_column(header_cols, 'version')
    date_idx = _find_column(header_cols, 'date')
    if version_idx is None or date_idx is None:
        errors.append(f'{path}: {heading} table missing Version/Date columns')
        return errors

    dates: List[datetime] = []
    saw_row = False
    for row in rows:
        if len(row) <= max(version_idx, date_idx):
            errors.append(f'{path}: {heading} row missing columns')
            continue
        version = row[version_idx]
        date = row[date_idx]
        if not VERSION_RE.match(version):
            errors.append(f"{path}: {heading} invalid version '{version}'")
        if date == 'YYYY-MM-DD':
            saw_row = True
            continue
        if not DATE_RE.match(date):
            errors.append(f"{path}: {heading} invalid date '{date}'")
        else:
            dates.append(datetime.strptime(date, '%Y-%m-%d').replace(tzinfo=timezone.utc))
        saw_row = True

    if not saw_row:
        errors.append(f'{path}: {heading} has no data rows')
    else:
        _check_date_order(dates, path, heading, errors)

    return errors


def _validate_updates_table(
    path: Path,
    heading: str,
    header_cols: List[str],
    rows: List[List[str]],
) -> List[str]:
    """Validate updates table."""
    errors: List[str] = []
    date_idx = _find_column(header_cols, 'date')
    if date_idx is None:
        errors.append(f'{path}: {heading} table missing Date column')
        return errors

    dates: List[datetime] = []
    saw_row = False
    for row in rows:
        if len(row) <= date_idx:
            errors.append(f'{path}: {heading} row missing columns')
            continue
        date = row[date_idx]
        if not DATE_RE.match(date):
            errors.append(f"{path}: {heading} invalid date '{date}'")
        else:
            dates.append(datetime.strptime(date, '%Y-%m-%d').replace(tzinfo=timezone.utc))
        saw_row = True

    if not saw_row:
        errors.append(f'{path}: {heading} has no data rows')
    else:
        _check_date_order(dates, path, heading, errors)

    return errors


def _resolve_root() -> Path:
    if ROOT.is_absolute():
        return ROOT
    return (repo_root() / ROOT).resolve()


def _collect_ssot_files(root: Path, raw_paths: List[Path]) -> List[Path]:
    candidates = iter_text_paths(repo_root(), raw_paths or [root], suffixes=('.md',))
    ssot_files: List[Path] = []
    for path in candidates:
        try:
            path.relative_to(root)
        except ValueError:
            continue
        ssot_files.append(path)
    return ssot_files


def _scan_lines(lines: List[str], path: Path) -> List[str]:
    """Return scan lines."""
    errors: List[str] = []
    in_code = False
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        if _is_code_fence(line):
            in_code = not in_code
            idx += 1
            continue
        if in_code:
            idx += 1
            continue

        if HISTORY_HEADING_RE.match(line):
            heading = line.strip()
            header_cols, rows, next_idx = _parse_table(lines, idx + 1)
            if not header_cols:
                errors.append(f'{path}: {heading} table missing header row')
                idx = next_idx
                continue
            errors.extend(_validate_history_table(path, heading, header_cols, rows))
            idx = next_idx
            continue

        if UPDATES_HEADING_RE.match(line):
            heading = line.strip()
            header_cols, rows, next_idx = _parse_table(lines, idx + 1)
            if not header_cols:
                errors.append(f'{path}: {heading} table missing header row')
                idx = next_idx
                continue
            errors.extend(_validate_updates_table(path, heading, header_cols, rows))
            idx = next_idx
            continue

        idx += 1

    return errors


def _scan_file(path: Path) -> List[str]:
    """Return scan file."""
    text = read_text(path, encoding='utf-8-sig')
    lines = text.splitlines()
    return _scan_lines(lines, path)


def _run(args) -> int:
    root = _resolve_root()
    if not root.exists():
        emit_line('docs/ssot dir not found.', file=sys.stderr)
        return 2

    errors: List[str] = []
    ssot_files = _collect_ssot_files(root, args.paths)
    if not ssot_files:
        emit_line('No SSOT markdown files to check.')
        return 0

    for path in sorted(ssot_files):
        errors.extend(_scan_file(path))

    if errors:
        for err in errors:
            emit_line(f'- {err}')
        emit_line('\nVersion history check: FAIL')
        return 1

    emit_line('Version history check: PASS')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
