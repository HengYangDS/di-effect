"""Validate ADR metadata against the Version History table."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


LATEST_RE = re.compile(r'^- \*\*Latest Version\*\*:\s*(\d+\.\d+)\s*$')
UPDATED_RE = re.compile(r'^- \*\*Updated\*\*:\s*(\d{4}-\d{2}-\d{2})\s*$')
HISTORY_HEADING_RE = re.compile(r'^##\s+Version History\b', re.IGNORECASE)

# ============================================================================
# Helpers
# ============================================================================


def find_metadata(lines: List[str]) -> Tuple[Optional[str], Optional[str]]:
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


def parse_table_header(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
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


def find_version_history(lines: List[str]) -> Tuple[Optional[str], Optional[str]]:
    idx = 0
    while idx < len(lines):
        if HISTORY_HEADING_RE.match(lines[idx]):
            header_cols, row_idx = parse_table_header(lines, idx + 1)
            if not header_cols:
                return None, None

            version_idx, date_idx = _version_history_indices(header_cols)
            if version_idx is None or date_idx is None:
                return None, None
            return _find_version_row(lines, row_idx, version_idx, date_idx)
        idx += 1
    return None, None


def _version_history_indices(
    header_cols: List[str],
) -> Tuple[Optional[int], Optional[int]]:
    """Internal helper for version history indices."""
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


def main() -> int:
    root = repo_root()
    adr_root = root / 'docs' / 'ssot' / 'adr'
    errors = []

    for path in sorted(adr_root.glob('ADR-*.md')):
        lines = path.read_text(encoding='utf-8-sig').splitlines()
        latest, updated = find_metadata(lines)
        top_version, top_date = find_version_history(lines)

        if latest is None:
            errors.append(f'{path}: missing Latest Version metadata')
        if updated is None:
            errors.append(f'{path}: missing Updated metadata')
        if top_version is None or top_date is None:
            errors.append(f'{path}: missing Version History table data')
            continue
        if latest is not None and latest != top_version:
            errors.append(
                f'{path}: Latest Version {latest} does not match Version History {top_version}'
            )
        if updated is not None and updated != top_date:
            errors.append(
                f'{path}: Updated {updated} does not match Version History date {top_date}'
            )

    if errors:
        print('ADR metadata mismatches detected:')
        for err in errors:
            print(f'- {err}')
        return 1

    print('ADR metadata check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
