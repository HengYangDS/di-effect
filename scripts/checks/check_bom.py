"""Fail if UTF-8 BOM markers or CRLF line endings are present in source files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Iterable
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


EXCLUDED_PARTS = {
    '.git',
    '.mypy_cache',
    '.pytest_cache',
    '.ruff_cache',
    '.tox',
    '.venv',
    'build',
    'dist',
    'htmlcov',
    'node_modules',
    'venv',
    'var',
}

TEXT_SUFFIXES = {
    '.py',
    '.pyi',
    '.md',
    '.rst',
    '.txt',
    '.toml',
    '.yaml',
    '.yml',
    '.json',
    '.cfg',
    '.ini',
    '.sh',
    '.bat',
    '.ps1',
}

# ============================================================================
# Helpers
# ============================================================================


def should_scan(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES


def iter_scan_paths(root: Path) -> Iterable[Path]:
    for path in root.rglob('*'):
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_PARTS for part in rel_parts):
            continue
        try:
            if not path.is_file():
                continue
        except OSError:
            continue
        if not should_scan(path):
            continue
        yield path


def scan_file(path: Path) -> Tuple[bool, bool]:
    try:
        data = path.read_bytes()
    except OSError:
        return False, False
    return data.startswith(b'\xef\xbb\xbf'), b'\r\n' in data


def print_offenders(title: str, offenders: Iterable[Path]) -> None:
    print(title)
    for path in offenders:
        print(f'- {path}')


def main() -> int:
    root = repo_root()
    offenders = []
    crlf_offenders = []
    for path in iter_scan_paths(root):
        has_bom, has_crlf = scan_file(path)
        if has_bom:
            offenders.append(path.relative_to(root))
        if has_crlf:
            crlf_offenders.append(path.relative_to(root))

    failed = False
    if offenders:
        failed = True
        print_offenders('UTF-8 BOM markers detected:', offenders)
    if crlf_offenders:
        failed = True
        print_offenders('CRLF line endings detected:', crlf_offenders)
    if failed:
        return 1

    print('BOM/line ending check passed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
