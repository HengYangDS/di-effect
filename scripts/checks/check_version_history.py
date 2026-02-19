"""Check SSOT docs for version history sections."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


ROOT = Path('docs/ssot')

HISTORY_HEADING_RE = re.compile(
    r'^#{2,}\s+(?:\d+(?:\.\d+)?\.?\s+)?(version history|change log|changelog)\b',
    re.IGNORECASE,
)
UPDATES_HEADING_RE = re.compile(r'^#{2,}\s+recent updates\b', re.IGNORECASE)
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
VERSION_RE = re.compile(r'^\d+\.\d+$')

# ============================================================================
# Helpers
# ============================================================================


def is_code_fence(line: str) -> bool:
    return line.strip().startswith('```')


def find_table_header(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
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
    """Internal helper for collect table rows."""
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
    header_cols, row_idx = find_table_header(lines, start_idx)
    if not header_cols:
        return [], [], row_idx
    rows, next_idx = _collect_table_rows(lines, row_idx)
    return header_cols, rows, next_idx


def _check_date_order(dates: List[datetime], path: Path, heading: str, errors: List[str]) -> None:
    """Internal helper for check date order."""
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


def resolve_root() -> Path:
    if ROOT.is_absolute():
        return ROOT
    repo_root = Path(__file__).resolve().parents[2]
    return (repo_root / ROOT).resolve()


def _scan_lines(lines: List[str], path: Path) -> List[str]:
    """Internal helper for scan lines."""
    errors: List[str] = []
    in_code = False
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        if is_code_fence(line):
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
    """Internal helper for scan file."""
    text = path.read_text(encoding='utf-8-sig')
    lines = text.splitlines()
    return _scan_lines(lines, path)


def main() -> int:
    root = resolve_root()
    if not root.exists():
        print('docs/ssot dir not found.', file=sys.stderr)
        return 2

    errors: List[str] = []
    for path in sorted(root.rglob('*.md')):
        errors.extend(_scan_file(path))

    if errors:
        for err in errors:
            print(f'- {err}')
        print('\nVersion history check: FAIL')
        return 1

    print('Version history check: PASS')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
