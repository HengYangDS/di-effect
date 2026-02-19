"""Validate SSOT metadata blocks include required fields."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


KEY_RE = re.compile(r'^\s*-\s*\*\*([^*]+)\*\*:\s*')
SSOT_ADR_PARTS_MIN = 3

# ============================================================================
# Helpers
# ============================================================================


def skip_front_matter(lines: list) -> int:
    if lines and lines[0].strip() == '---':
        for idx in range(1, len(lines)):
            if lines[idx].strip() == '---':
                return idx + 1
        return len(lines)
    return 0


def find_h1(lines: list, start: int) -> int:
    for idx in range(start, len(lines)):
        if lines[idx].startswith('# '):
            return idx
    return -1


def collect_metadata(lines: list, start: int) -> list:
    idx = start
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines):
        return []
    if not lines[idx].lstrip().startswith('- '):
        return []
    metadata = []
    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            break
        if not line.lstrip().startswith('- '):
            break
        metadata.append(line.strip())
        idx += 1
    return metadata


def has_last_updated(fields: set, is_adr: bool) -> bool:
    return bool(
        'last updated' in fields
        or 'last update' in fields
        or 'date' in fields
        or (is_adr and 'updated' in fields)
    )


def _extract_fields(metadata: list) -> set:
    """Internal helper for extract fields."""
    fields = set()
    for line in metadata:
        match = KEY_RE.match(line)
        if match:
            fields.add(match.group(1).strip().lower())
    return fields


def _is_adr_path(rel_path: Path) -> bool:
    """Return whether adr path."""
    return (
        len(rel_path.parts) >= SSOT_ADR_PARTS_MIN
        and rel_path.parts[0] == 'docs'
        and rel_path.parts[1] == 'ssot'
        and rel_path.parts[2] == 'adr'
        and rel_path.name.startswith('ADR-')
    )


def _validate_fields(
    fields: set,
    *,
    rel_path: Path,
    h1_idx: int,
    is_adr: bool,
) -> list:
    """Validate fields."""
    issues = []
    if 'reference map' not in fields:
        issues.append(f'{rel_path}:{h1_idx + 1} metadata missing Reference map')
    if 'status' not in fields:
        issues.append(f'{rel_path}:{h1_idx + 1} metadata missing Status')
    if not has_last_updated(fields, is_adr):
        issues.append(f'{rel_path}:{h1_idx + 1} metadata missing Last Updated/Date')
    return issues


def _scan_ssot_file(path: Path, root: Path) -> list:
    """Internal helper for scan ssot file."""
    if not path.is_file():
        return []
    rel_path = path.relative_to(root)
    text = path.read_text(encoding='utf-8-sig', errors='replace')
    lines = text.splitlines()
    start = skip_front_matter(lines)
    h1_idx = find_h1(lines, start)
    if h1_idx == -1:
        return []
    metadata = collect_metadata(lines, h1_idx + 1)
    if not metadata:
        return [f'{rel_path}:{h1_idx + 1} missing metadata block']
    fields = _extract_fields(metadata)
    return _validate_fields(fields, rel_path=rel_path, h1_idx=h1_idx, is_adr=_is_adr_path(rel_path))


def main() -> int:
    root = repo_root()
    ssot_root = root / 'docs' / 'ssot'
    errors = []

    for path in sorted(ssot_root.rglob('*.md')):
        errors.extend(_scan_ssot_file(path, root))

    if errors:
        print('SSOT metadata issues detected:')
        for item in errors:
            print(f'- {item}')
        print(
            'Add metadata bullets after the H1 with Status, Last Updated (or Date),'
            ' and Reference map.'
        )
        return 1

    print('SSOT metadata check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
